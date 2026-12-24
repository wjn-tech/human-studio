"""Static quality gates for the fixed-index Human Studio body.

Lengths in m internally. BVH result is triangle contact, not animation testing.
The neutral mesh is the reference: no requirement to artificially mirror its sculpt.
"""
from __future__ import annotations

import hashlib
from collections import OrderedDict
import numpy as np

_REPORT_VERSION = 1
_BVH_CACHE: OrderedDict = OrderedDict()
_EDGE_CACHE: OrderedDict = OrderedDict()
_MIRROR_CACHE: OrderedDict = OrderedDict()


def _hash_array(arr, dtype) -> str:
    a = np.asarray(arr, dtype=dtype, order='C')
    h = hashlib.sha256()
    h.update(np.asarray(a.shape, dtype='<i8').tobytes())
    h.update(a.tobytes())
    return h.hexdigest()


def topology_hash(flat, counts) -> str:
    """Stable fingerprint of *ordered* polygon connectivity, not just triangulation."""
    flat = np.asarray(flat, dtype='<i4', order='C')
    counts = np.asarray(counts, dtype='<i4', order='C')
    h = hashlib.sha256()
    h.update(b'HumanStudio.Topology.V1\0')
    h.update(np.asarray([flat.size, counts.size], dtype='<i8').tobytes())
    h.update(counts.tobytes())
    h.update(flat.tobytes())
    return h.hexdigest()


def uv_hash(uv) -> str:
    return _hash_array(uv, '<f4')


def _q(x, qq=(.01, .5, .95, .99)):
    return [float(i) for i in np.quantile(x, qq)] if len(x) else []


def _edges(tri):
    k = _hash_array(tri, '<i4')
    if k in _EDGE_CACHE:
        return _EDGE_CACHE[k]
    e = np.concatenate([tri[:, [0,1]], tri[:, [1,2]], tri[:, [2,0]]], axis=0)
    e = np.sort(e, axis=1)
    u, counts = np.unique(e, axis=0, return_counts=True)
    _EDGE_CACHE[k] = (u, counts)
    if len(_EDGE_CACHE) > 4:
        _EDGE_CACHE.popitem(last=False)
    return u, counts


def _bvh_pairs(v, tri):
    from mathutils.bvhtree import BVHTree
    bh = BVHTree.FromPolygons(v.tolist(), tri.tolist(), all_triangles=True, epsilon=0.0)
    pairs = np.asarray(bh.overlap(bh), dtype=np.int64).reshape(-1, 2)
    pairs = pairs[pairs[:, 0] < pairs[:, 1]]
    if len(pairs):
        shares_index = (tri[pairs[:,0], :, None] == tri[pairs[:,1], None, :]).any(axis=(1,2))
        pairs = pairs[~shares_index]
    return {tuple(x) for x in pairs.tolist()}


def _body_volume(v, tri, rim):
    """Signed volume in m³, with artificial triangular fan on the open neck only."""
    v0 = v - v.mean(axis=0)
    a = v0[tri]
    integral = np.einsum('ij,ij->i', a[:,0], np.cross(a[:,1],a[:,2])).sum()/6.0
    if rim.size:
        # Oppose the oriented open boundary of the mesh. This works even when
        # the exported head correspondence is not sorted by a winding convention.
        u, counts = _edges(tri)
        b = u[counts == 1]
        b = b[np.isin(b,rim).all(axis=1)]
        if len(b):
            directed = np.concatenate([tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]]],axis=0).astype(np.int64)
            nn = len(v)
            ordered = np.sort(directed,axis=1)
            codes=ordered[:,0]*nn + ordered[:,1]
            sel=np.isin(codes,b[:,0].astype(np.int64)*nn+b[:,1])
            edges=directed[sel]
            mid = v0[rim].mean(axis=0)
            integral += float(np.cross(v0[edges[:,1]],v0[edges[:,0]]).sum(axis=0) @ mid)/6.0
    return float(abs(integral))


def _mirror(v0):
    method = "reciprocal_nearest_scipy"
    k = _hash_array(v0,'<f4')
    if k in _MIRROR_CACHE:
        return _MIRROR_CACHE[k]
    reflect = np.array([-1.,1.,1.])
    try:
        from scipy.spatial import cKDTree
        distance,j = cKDTree(v0).query(v0*reflect,k=1)
        i = np.arange(len(v0))
        keep = (j[j] == i) & (i < j) & (distance < .006)
        match = np.column_stack([i[keep],j[keep]])
        baseline = distance[keep]
    except ImportError:
        method = "sampled_directed_nearest_numpy"
        # Pure NumPy fallback: stratified sample, nearest in the opposite half;
        # explicitly marked non-mutual. Intended only for a UI diagnostic.
        i = np.flatnonzero(v0[:,0]>.02)[::max(1,len(v0)//350)]
        s = np.flatnonzero(v0[:,0]<-.02)
        nearest = []
        distances = []
        for point in v0[i]*reflect:
            d = np.linalg.norm(v0[s]-point,axis=1)
            k0 = np.argmin(d)
            nearest.append(s[k0])
            distances.append(d[k0])
        distance=np.asarray(distances)
        keep=distance<.006
        match=np.column_stack([i[keep],np.asarray(nearest)[keep]])
        baseline=distance[keep]
    _MIRROR_CACHE[k] = (match, baseline, method)
    if len(_MIRROR_CACHE)>4:
        _MIRROR_CACHE.popitem(last=False)
    return match, baseline, method


def check(base, v, tri, body_rim, head_rim, head_dz, strict=True):
    """Return JSON-compatible diagnostics. strict=True checks sampled static BVH.

    Raises ValueError for incompatible input indexing, never silently accepts
    unavailable BVH. Existing intersection candidates are separately reported.
    """
    base=np.asarray(base,dtype=np.float64)
    v=np.asarray(v,dtype=np.float64)
    tri=np.asarray(tri,dtype=np.int32)
    rim=np.asarray(body_rim,dtype=np.int32).ravel()
    hh=np.asarray(head_rim,dtype=np.float64)
    dz=float(np.asarray(head_dz).ravel()[0])
    if v.shape!=base.shape or base.ndim!=2 or base.shape[1]!=3:
        raise ValueError('Canonical vertex shape changed')
    if tri.ndim!=2 or tri.shape[1]!=3 or np.min(tri)<0 or np.max(tri)>=len(base):
        raise ValueError('Invalid canonical triangle indices')
    if hh.shape != (len(rim),3) or (len(rim) and (rim.min()<0 or rim.max()>=len(base))):
        raise ValueError('Invalid head/body correspondence')
    if not np.isfinite(v).all() or not np.isfinite(dz):
        return {'schema_version':_REPORT_VERSION,'pass':False,'failures':['non_finite_positions']}
    r0=base[tri];r1=v[tri]
    n0=np.cross(r0[:,1]-r0[:,0],r0[:,2]-r0[:,0]);n=np.cross(r1[:,1]-r1[:,0],r1[:,2]-r1[:,0])
    a0=np.linalg.norm(n0,axis=1); a=np.linalg.norm(n,axis=1)
    ar=a/np.maximum(a0,1e-14)
    cosine=np.einsum('ij,ij->i',n0,n)/np.maximum(a0*a,1e-30)
    degenerate=(a<=1e-13)&(a0>1e-13)
    flips=(cosine<0)&(a0>1e-13)&(a>1e-13)
    edges, incidence=_edges(tri)
    d0=np.linalg.norm(base[edges[:,1]]-base[edges[:,0]],axis=1)
    d1=np.linalg.norm(v[edges[:,1]]-v[edges[:,0]],axis=1)
    m=d0>=.00010
    ratios=d1[m]/d0[m]
    face_z=r0[:,:,2].mean(axis=1)
    z0,z1=base[:,2].min(),base[:,2].max()
    regions={}
    for nm,L,H in [('distal_feet',0,.11),('calf',.11,.27),('thigh',.27,.54),('lower_torso',.54,.72),('upper_torso',.72,.93),('neck_socket',.93,1.01)]:
        k=(face_z>=z0+L*(z1-z0))&(face_z<z0+H*(z1-z0))
        if k.any():
            regions[nm]={'rest_area_m2':float(a0[k].sum()/2),'area_ratio':float(a[k].sum()/max(a0[k].sum(),1e-14)), 'triangle_area_ratio_P05_P50_P95':_q(ar[k],(.05,.50,.95))}
    gap=np.linalg.norm(v[rim]-(hh+[0,0,dz]),axis=1)*1000 if len(rim) else np.array([])
    neutral_gap=np.linalg.norm(base[rim]-hh,axis=1)*1000 if len(rim) else np.array([])
    neck_faces=np.any(np.isin(tri,rim),axis=1) if len(rim) else np.zeros(len(tri),bool)
    neck_angles=np.rad2deg(np.arccos(cosine[neck_faces].clip(-1,1)))
    hand_base_floor=float(base[:,2].min())
    floor_mm=float(v[:,2].min()*1000)
    floor_change_mm=float((v[:,2].min()-hand_base_floor)*1000)
    moving=v-base
    match,distance,mirror_method=_mirror(base)
    err=np.linalg.norm(moving[match[:,0]]-moving[match[:,1]]*[-1,1,1],axis=1)*1000 if len(match) else np.array([])
    volume0=_body_volume(base,tri,rim); volume1=_body_volume(v,tri,rim)
    failures=[]; warnings=[]
    if len(gap) and gap.max()>max(.025,float(neutral_gap.max())+.01):
        failures.append('neck_seam_over_limit')
    if not len(rim):
        warnings.append('neck_correspondence_unavailable')
    if len(neck_angles) and np.quantile(neck_angles,.95)>25:
        failures.append('neck_rim_normal_jump_p95')
    if abs(floor_change_mm)>.35:
        failures.append('rest_sole_floor_shift')
    if degenerate.any():
        failures.append('new_degenerate_triangles')
    if flips.any():
        failures.append('possible_reversed_triangles_requires_review')
    if len(ratios) and (np.quantile(ratios,.99)>1.45 or np.quantile(ratios,.01)<.62):
        failures.append('edge_strain_p01_p99')
    if any(x['area_ratio']<.72 for x in regions.values()):
        failures.append('regional_support_area_loss')
    if len(err) and np.quantile(err,.95)>4.5:
        warnings.append('asymmetric_displacement_p95_above_4_5mm')
    if strict:
        try:
            kk=(_hash_array(base,'<f4'),_hash_array(tri,'<i4'))
            existing=_BVH_CACHE.get(kk)
            if existing is None:
                existing=_bvh_pairs(base,tri)
                _BVH_CACHE[kk]=existing
                if len(_BVH_CACHE)>4:
                    _BVH_CACHE.popitem(last=False)
            hits=existing if np.array_equal(v,base) else _bvh_pairs(v,tri)
            new=hits-existing
            intersection={'status':'checked_BVH_same_fixed_triangulation', 'all_nonadjacent_candidates':len(hits),'neutral_candidates':len(existing),'new_nonadjacent_candidates':len(new),'sample_new_triangle_pairs':sorted(new)[:18]}
            if new:
                failures.append('new_nonadjacent_triangle_contact_candidates')
        except ImportError:
            intersection={'status':'not_run_mathutils_missing'}
            failures.append('strict_self_intersection_backend_unavailable')
    else:
        intersection={'status':'not_run_quick_mode'}
    return {
        'schema_version':_REPORT_VERSION,'mode':'strict' if strict else 'quick',
        'pass':not failures,'failures':failures,'warnings':warnings,
        'vertices':len(v),'triangles':len(tri),'triangle_index_sha256':_hash_array(tri,'<i4'),
        'vertex_set_shape_preserved':v.shape==base.shape,
        'new_degenerate_triangles':int(degenerate.sum()),'possible_reversed_triangles':int(flips.sum()),
        'possible_reversed_triangle_indices':np.flatnonzero(flips).tolist()[:40],
        'edge_length_ratio_P01_P50_P95_P99':_q(ratios),
        'edge_length_ratio_min_max': [float(ratios.min()),float(ratios.max())] if len(ratios) else [],
        'edge_length_test_min_original_mm':.10,
        'triangle_area_ratio_P01_P50_P95_P99':_q(ar),
        'regional_surface_area_and_collapse_proxy':regions,
        'global_closed_at_neck_volume_liters':[volume0*1000,volume1*1000],
        'closed_at_neck_body_volume_ratio':volume1/max(volume0,1e-15),
        'floor_world_z_mm':floor_mm,'floor_change_from_neutral_mm':floor_change_mm,
        'neck_gap_max_mm':float(gap.max()) if len(gap) else None,
        'neck_gap_neutral_max_mm':float(neutral_gap.max()) if len(gap) else None,
        'neck_gap_P50_P95_mm':_q(gap,(.5,.95)),
        'neck_body_surface_normal_change_P50_P95_Max_deg':_q(neck_angles,(.5,.95,1)),
        'approximate_mirror_pair_count':len(match),'mirror_method':mirror_method,
        'mirror_neutral_vertex_mismatch_P50_P95_mm':_q(distance*1000,(.5,.95)),
        'mirror_displacement_error_P50_P95_P99_mm':_q(err,(.5,.95,.99)),
        'nonmanifold_more_than_two_face_edges':int((incidence>2).sum()),
        'triangle_boundary_edges':int((incidence==1).sum()),
        'self_intersection':intersection,
        'limitations':['A negative neutral-to-deformed normal dot is a review candidate, not proof of polygon orientation change.','Regional surface-area collapse is a proxy, not anatomical tissue volume; body volume uses an artificial neck closure.','Head-body geometric fit here checks corresponding rim coordinates and change of body rim normals; separate-object penetration also needs a shell geometry test.','Measurement target error is validated by the independent suite; this function does not accept targets.','No skeleton, motion or manual art approval is inferred.'],
    }
