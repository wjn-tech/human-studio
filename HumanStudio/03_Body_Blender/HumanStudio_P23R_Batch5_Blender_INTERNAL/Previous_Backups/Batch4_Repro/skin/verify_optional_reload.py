import bpy,hashlib,json,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build_v2_skin import geom_record,graph_fingerprint,body_attr_digest
root=Path(__file__).resolve().parent
m=bpy.data.materials['HS_Skin_Head'];body=bpy.data.materials['HS_Skin_Body'];master=m.node_tree.nodes['HS_SKIN_MASTER'];assert master.node_tree==body.node_tree.nodes['HS_SKIN_MASTER'].node_tree
image=next(n.image for n in m.node_tree.nodes if n.type=='TEX_IMAGE' and n.image is not None)
report=json.loads((root/'Optional_Internal_Normal_Attach_Report.json').read_text())
assert image.colorspace_settings.name=='Non-Color'
assert image.packed_file is not None
s=hashlib.sha256(bytes(image.packed_file.data)).hexdigest();assert s==report['map_sha256']
assert tuple(image.size)==(1024,1024)
head=bpy.data.objects['Head Canonical V2 | candidate | source-first'];neck=bpy.data.objects['HS_V2_Neck | collar bridge']
assert neck.data.materials[0]==m
geom=geom_record(head);assert geom['topology']==report['gate_descriptor']['target_topology_sha256'];assert geom['v']==report['gate_descriptor']['target_position_sha256'];assert geom['uv'][geom['active_uv']]==report['gate_descriptor']['target_uv_sha256']
weights=np.array([v.value for v in head.data.attributes['HS_V2_MacroNormalWeight'].data]);nw=np.array([v.value for v in neck.data.attributes['HS_V2_MacroNormalWeight'].data]);assert (weights[:170]==0).all() and (nw==0).all()
assert not master.inputs['Macro Normal Strength'].is_linked and master.inputs['Macro Normal Strength'].default_value==0
assert len(master.inputs['Surface Normal'].links)==1
gain=next(n for n in m.node_tree.nodes if n.label=='V2 macro normal review gain')
assert abs(gain.inputs[1].default_value-.25)<1e-7
q={'pass':True,'packed_original_map_sha256_match':True,'packed_size':list(image.size),'Non_Color':True,'actual_active_uv':geom['active_uv'],'head_geometry_uv_hash_match':True,'seam_weight_zero':True,'macro_strength':gain.inputs[1].default_value,'source_group_shared':True}
(root/'Optional_Normal_Reload_QA.json').write_text(json.dumps(q,indent=2)+'\n');print('OPTIONAL_RELOAD_PASS',q)
