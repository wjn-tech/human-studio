# Blender batch verification after relocating extract.
import bpy,json,sys
from pathlib import Path
t=bpy.data.materials['HS_Skin_Body'].node_tree
u=t.nodes['HS_Gated_TangentNormal'].image
q=bpy.data.materials['HS_Skin_Head'].node_tree
n=t.nodes['HS_SKIN_MASTER']
assert u.source=='TILED' and u.colorspace_settings.name=='Non-Color'
bounds={i.number:list(i.size) for i in u.tiles}
assert bounds=={i:[2048,2048] for i in range(1001,1012)},bounds
assert all('Body_UV_v14'==a.uv_map for a in t.nodes if a.type=='UVMAP')
assert n.inputs['Macro Normal Strength'].links[0].from_node.name=='HS_Neck_MacroNormal_Fade'
assert not q.nodes['HS_SKIN_MASTER'].inputs['UV Tangent Normal'].is_linked
assert not next(x for x in t.nodes if x.type=='OUTPUT_MATERIAL').inputs['Displacement'].is_linked
assert 'AO_Not_Connected' in t.nodes['HS_Geometry_AO_Not_Connected'].name and not any(t.nodes['HS_Geometry_AO_Not_Connected'].outputs[i].links for i in range(len(t.nodes['HS_Geometry_AO_Not_Connected'].outputs)))
p=Path(sys.argv[-1]);p.write_text(json.dumps({'actual_blender':bpy.app.version_string,'relocated_udim_tiles':bounds,'uv_preserved':True,'ao_and_height_not_render_applied':True,'neck_fade_socket_verified':True},indent=2)+'\n')
