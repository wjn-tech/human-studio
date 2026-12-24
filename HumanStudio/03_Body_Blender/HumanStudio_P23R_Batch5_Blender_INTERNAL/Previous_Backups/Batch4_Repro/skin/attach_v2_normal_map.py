"""Optional post-skin approved V2 normal map attachment. No source or geometry edits.
Requires independent report-based explicit internal-review gate. Save a NEW file.
"""
import argparse,json,sys
from pathlib import Path
import numpy as np,bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build_v2_skin import bake_gate,geom_record,body_attr_digest,graph_fingerprint,sha_file
p=argparse.ArgumentParser();p.add_argument('--normal-map',required=True);p.add_argument('--normal-report',required=True);p.add_argument('--output',required=True);p.add_argument('--report',required=True);p.add_argument('--normal-strength',type=float,default=.25)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
src=Path(bpy.data.filepath).resolve();out=Path(a.output).resolve()
if src==out:raise ValueError('Will not overwrite source')
if not 0<=a.normal_strength<=.35:raise ValueError('V2 macro normal art-review limit [0,.35]')
body=bpy.data.objects['Body Canonical | P2.1 v14 Long Arc Toe Ends'];head=bpy.data.objects['Head Canonical V2 | candidate | source-first'];neck=bpy.data.objects['HS_V2_Neck | collar bridge']
bf=graph_fingerprint(body.data.materials[0]);ba=body_attr_digest(body.data)
before={o.name:geom_record(o) for o in bpy.data.objects if o.type=='MESH'}
meta=bake_gate(a.normal_report,a.normal_map,before[head.name])
mat=head.data.materials[0]
if mat.name!='HS_Skin_Head' or neck.data.materials[0]!=mat:raise ValueError('Expected existing shared V2 shader')
if any(n.type=='TEX_IMAGE' for n in mat.node_tree.nodes):raise ValueError('Existing image is already connected; refuse to overwrite')
tree=mat.node_tree;node=tree.nodes['HS_SKIN_MASTER']
assert node.node_tree==body.data.materials[0].node_tree.nodes['HS_SKIN_MASTER'].node_tree
assert node.inputs['Macro Normal Strength'].default_value==0.
uv=tree.nodes.new('ShaderNodeUVMap');uv.uv_map=head.data.uv_layers.active.name;uv.location=(-1080,-730)
tex=tree.nodes.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(str(Path(a.normal_map).resolve()),check_existing=False);tex.image.colorspace_settings.name='Non-Color';tex.image.pack();tex.location=(-850,-730);tex.label='V2 verified tangent normal / internal review only'
tree.links.new(uv.outputs['UV'],tex.inputs['Vector'])
normal=tree.nodes.new('ShaderNodeNormalMap');normal.space='TANGENT';normal.uv_map=head.data.uv_layers.active.name;normal.inputs['Strength'].default_value=1.;normal.location=(-530,-730)
tree.links.new(tex.outputs['Color'],normal.inputs['Color'])
gate=tree.nodes.new('ShaderNodeAttribute');gate.attribute_name='HS_V2_MacroNormalWeight';gate.location=(-850,-1010)
gain=tree.nodes.new('ShaderNodeMath');gain.operation='MULTIPLY';gain.inputs[1].default_value=a.normal_strength;tree.links.new(gate.outputs['Fac'],gain.inputs[0]);gain.location=(-530,-1010);gain.label='V2 macro normal review gain'
mix=tree.nodes.new('ShaderNodeMix');mix.data_type='VECTOR';mix.location=(-190,-730)
tree.links.new(gain.outputs[0],mix.inputs[0]);tree.links.new(tree.nodes['Geometry'].outputs['Normal'],mix.inputs[4]);tree.links.new(normal.outputs['Normal'],mix.inputs[5]);tree.links.new(mix.outputs[1],node.inputs['Surface Normal'])
weights_head=np.array([v.value for v in head.data.attributes['HS_V2_MacroNormalWeight'].data]);weights_bridge=np.array([v.value for v in neck.data.attributes['HS_V2_MacroNormalWeight'].data])
assert (weights_head[:170]==0).all() and (weights_bridge==0).all()
assert before=={o.name:geom_record(o) for o in bpy.data.objects if o.type=='MESH'}
assert bf==graph_fingerprint(body.data.materials[0]) and ba==body_attr_digest(body.data)
bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
report={'status':'V2 source-derived tangent normal attached only under explicit internal-review gate','geometry_uv_unchanged':True,'body_shader_unchanged':True,'body_attrs_unchanged':True,'shared_p23m_skin_master_unchanged':True,'head_and_bridge_same_material':True,'packed_image':tex.image.name,'map_sha256':sha_file(a.normal_map),'gate_descriptor':meta,'macro_normal_strength':a.normal_strength,'macro_normal_weights_head_zero_on_rim':True,'macro_normal_weights_bridge_all_zero':True,'effective_uv_layer':uv.uv_map,'old_face_bake_assigned':False,'displacement_applied':False,'license':'internal-only; asset source commercial use not established'}
Path(a.report).write_text(json.dumps(report,indent=2)+'\n');print('NORMAL_ATTACH_PASS',json.dumps(report))
