"""First expanded measurements for Human Studio, calibrated on the frozen mesh.

Section dimensions are world-axis ranges of an actual central closed shell.
Lengths/angles are mesh-surface guides, not skeletal/clinical measurements.
"""
import math
import numpy as np
from .engine import _loops

SURFACE_GUIDES = {
    "rib_low_left": (0.075, -0.083, 1.205),
    "rib_low_right": (-0.075, -0.083, 1.205),
    "rib_high_left": (0.075, -0.073, 1.375),
    "rib_high_right": (-0.075, -0.073, 1.375),
    "slope_inside_left": (0.072, 0.020, 1.446),
    "slope_inside_right": (-0.072, 0.020, 1.446),
}
PLANES = {"body": (1.185, .145), "neck": (1.464, .095),
          "pelvis": (.955, .220), "waist": (1.150, .155)}

def _central_section(v, tri, level, xcenter):
    def crosses(r):
        x = r[:-1, 0] - xcenter
        return x.min() < 0 < x.max()
    candidates = [a for a in _loops(v, tri, 2, level) if crosses(a[0])]
    return max(candidates, key=lambda a: a[2])[0] if candidates else None

def calibrate(v0, tri):
    """Capture original vertex IDs for all later evaluations (never by re-selection)."""
    v0 = np.asarray(v0, float)
    figures = {}
    for name, (level, half_width) in PLANES.items():
        if _central_section(v0, tri, level, 0.) is None:
            raise ValueError(f"no closed central {name} calibration section")
        ids = np.flatnonzero(np.abs(v0[:, 0]) < half_width)
        ids = ids[np.argsort(np.abs(v0[ids, 2]-level), kind="stable")[:24]]
        figures[name] = {"donors": ids.tolist(), "offset_m": float(level-v0[ids,2].mean()),
                         "baseline_z_m": level}
    points = {name: int(np.argmin(np.sum((v0-xyz)**2,axis=1)))
              for name,xyz in SURFACE_GUIDES.items()}
    return {"schema": 1, "space": "m; Z up, -Y front", "planes": figures, "points": points}

def augment(result, v, tri, landmarks, head_top, paths=None, refs=None):
    """Add mesh observables in-place; uses base-calibrated material carriers.

    Optional refs: the output of calibrate on frozen vertices, strongly
    recommended when evaluating morphed geometry. A legacy no-refs call obtains
    section shifts from previously calibrated P2.2 landmark plane carriers.
    """
    v = np.asarray(v, float)
    def rec(name, value, path=None):
        result[name] = float(value)
        if paths is not None and path is not None:
            paths[name] = np.asarray(path, dtype=float)
    guides = landmarks["points"]
    proxies = refs["points"] if refs is not None else landmarks.get("batch1_point_indices", {})
    pg = landmarks["planes"]
    legacy = {"body":pg["waist_circ"], "neck":pg["neck_circ"],
              "pelvis":pg["pelvis_width"], "waist":pg["waist_circ"]}
    xcenter = float(np.mean(v[landmarks["groups"]["neck_upper"],0]))
    for name, axes in {"body":("width","depth"), "neck":("width","depth"),
                       "pelvis":("depth",), "waist":("width",)}.items():
        cc = refs["planes"][name] if refs is not None else legacy[name]
        level = float(np.mean(v[cc["donors"],2]) + cc["offset_m"])
        if refs is None:
            level += PLANES[name][0] - cc["base_plane_m"]
        trace = _central_section(v, tri, level, xcenter)
        for typ in axes:
            ax = ("width","depth").index(typ)
            value = np.nan if trace is None else np.ptp(trace[:,ax])
            line = None
            if trace is not None:
                line = [trace[trace[:,ax].argmin()], trace[trace[:,ax].argmax()]]
                line = np.asarray(line).copy()
                line[:,1-ax] = line[:,1-ax].mean()  # axis-projected segment
            rec(name+"_"+typ, value, line)
    crotch, low_neck = [v[guides[n]] for n in ("crotch","anterior_neck_base")]
    upper_neck = np.mean(v[landmarks["groups"]["neck_upper"]], axis=0)
    centerline = lambda a,b: np.array([[a[0],a[1],a[2]], [a[0],a[1],b[2]]])
    rec("torso_length", low_neck[2]-crotch[2], centerline(crotch,low_neck))
    rec("neck_length", upper_neck[2]-low_neck[2], centerline(low_neck,upper_neck))
    for name in ("rib_length","shoulder_slope"):
        values = []
        for side in ("left","right"):
            if name == "rib_length":
                aidx, bidx = (proxies.get(f"rib_{tier}_{side}") for tier in ("low","high"))
            else:
                aidx, bidx = proxies.get(f"slope_inside_{side}"), guides[f"shoulder_{side}"]
            if aidx is None or bidx is None:
                values.append(np.nan)
                continue
            a,b = v[aidx],v[bidx]
            if name == "rib_length":
                val = b[2] - a[2]
                path = centerline(a,b)
            else:
                val = math.atan2(a[2]-b[2], abs(b[0]-a[0]))
                path = [a, [b[0],a[1],b[2]]]
            values.append(val)
            rec(name+"_"+side, val, path)
        rec(name, np.mean(values))
    for name, numerator, denominator in (
        ("shoulder_waist_ratio","shoulder_width","waist_width"),
        ("waist_hip_ratio","waist_circ","hip_circ"),
        ("leg_height_ratio","leg_length","height"),
        ("armspan_height_ratio","armspan","height"),
        ("torso_height_ratio","torso_length","height"),
        ("neck_width_depth_ratio","neck_width","neck_depth"),
        ("rib_width_depth_ratio","rib_width","rib_depth"),
    ):
        a, b = result.get(numerator, np.nan), result.get(denominator, np.nan)
        rec(name, a/b if b > 0 else np.nan)
    return result
