import sys,json,argparse
from pathlib import Path
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build_v2_skin import geom_record,body_attr_digest,graph_fingerprint
root=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--report',type=Path,default=root/'Head_Skin_Material_Report.json');p.add_argument('--out',type=Path,default=root/'Skin_Reload_MaterialLab_QA.json');args=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []);r=json.loads(args.report.read_text())
body=bpy.data.objects['Body Canonical | P2.1 v14 Long Arc Toe Ends'];head=bpy.data.objects['Head Canonical V2 | candidate | source-first'];neck=bpy.data.objects['HS_V2_Neck | collar bridge']
bm=body.data.materials[0];hm=head.data.materials[0]
assert bm.name=='HS_Skin_Body' and hm.name=='HS_Skin_Head' and neck.data.materials[0]==hm
assert bm.node_tree.nodes['HS_SKIN_MASTER'].node_tree==hm.node_tree.nodes['HS_SKIN_MASTER'].node_tree
assert graph_fingerprint(bm)==r['bodyShaderHashBefore']
assert body_attr_digest(body.data)==r['bodySkinAttributesBefore']
for obj,k in [(head,'headGeometry'),(body,'bodyGeometry'),(neck,'neckGeometry')]:assert geom_record(obj)==r[k]
# Actual source Material Lab target and shader output contract, no changes.
addon=Path('Neck_R4/revised/Human_Studio_Core/blender_addon')
sys.path.insert(0,str(addon.resolve()))
from material_lab import _targets
targets=_targets(bpy.context.scene)
assert len(targets)==2 and {q[0].name for q in targets}=={'HS_Skin_Body','HS_Skin_Head'}
msg={'pass':True,'reload_exact_body_shader_and_attributes':True,'head_body_bridge_geometry_uv_equal_source':True,'shared_skin_master':hm.node_tree.nodes['HS_SKIN_MASTER'].node_tree.name,'material_lab_actual_targets':[q[0].name for q in targets]}
args.out.write_text(json.dumps(msg,indent=2)+'\n');print('VERIFY_PASS',msg)
