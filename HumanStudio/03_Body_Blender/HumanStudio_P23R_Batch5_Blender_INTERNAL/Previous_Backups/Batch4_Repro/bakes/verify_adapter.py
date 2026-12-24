"""Promote only when measured, and user/team has approved optional internal test."""
import hashlib,json,struct
from pathlib import Path
p=Path(__file__).parent;r=json.loads((p/'Head_V2_Bake_Report.json').read_text())
f=p/'Head_V2_Normal_OpenGL.png';d=f.read_bytes()
wi,he,b,c=struct.unpack('>IIBB',d[16:26]);assert wi==he==r['res'] and b==16 and c==2
h=hashlib.sha256(d).hexdigest();assert r['file_sha256'][f.name]==h
assert r['valid_hits']/r['covered']>.88 and r['trusted_gt_60']/r['covered']>.55
print(json.dumps(dict(map_sha256=h,target_topology_sha256=r['head_ordered_topology_sha256'],
 target_position_sha256=r['head_basis_sha256'],target_uv_sha256=r['uv_sha256'],uv_layer=r['atlas'],
 encoding='tangent_space_normal_rgb',color_space='Non-Color',gate='approved_for_internal_material_review',
 assets_only=True, resolution=[wi,he],coverage_hits=r['valid_hits']/r['covered'],trusted_coverage=r['trusted_gt_60']/r['covered']),indent=2))
