"""Exercise actual Material Lab entry points on the integrated scene, no saved mutations."""
from pathlib import Path
import bpy,numpy as np,hashlib,json,sys
R=Path(__file__).resolve().parent;ROOT=R.parent.parent/'B5_input/B4';CORE=ROOT/'Human_Studio_Core';sys.path.insert(0,str(CORE/'blender_addon'))
import material_lab as lab
lab.register();s=bpy.context.scene
def fingerprint(o):
 m=o.data;a=np.empty(len(m.vertices)*3,np.float32);m.vertices.foreach_get('co',a);l=np.empty(len(m.loops),np.int32);m.loops.foreach_get('vertex_index',l)
 u={}
 for layer in m.uv_layers:
  aa=np.empty(len(m.loops)*2,np.float32);layer.data.foreach_get('uv',aa);u[layer.name]=hashlib.sha256(aa.tobytes()).hexdigest()
 return dict(coords=hashlib.sha256(a.tobytes()).hexdigest(),indices=hashlib.sha256(l.tobytes()).hexdigest(),uv=u,active=m.uv_layers.active.name if m.uv_layers.active else None)
def slots():
 return {o.name:[(q.link,q.material.name if q.material else None)for q in o.material_slots]for o in s.objects if o.type=='MESH'}
mesh={o.name:fingerprint(o)for o in s.objects if o.type=='MESH'};oldslots=slots()
body=bpy.data.materials['HS_Skin_Body'];head=bpy.data.materials['HS_Skin_Head']
masters=[body,head];data=[]
for mode,label,_ in lab.MODES:
 lab.apply(s,mode=mode,authored_detail=True);bpy.context.view_layer.update()
 assert all(fingerprint(s.objects[k])==v for k,v in mesh.items())
 for m in masters:
  tree=m.node_tree;out=next(n for n in tree.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output);assert len(out.inputs['Surface'].links)==1
 data.append({'mode':mode,'status':'PASS'})
lab.apply(s,reset=True);bpy.context.view_layer.update()
assert slots()==oldslots
assert all(fingerprint(s.objects[k])==v for k,v in mesh.items())
assert all(not o.get('_hsml_original_slot_links_v1')for o in s.objects)
rep={'modes':data,'all_modes_passed':True,'reset_material_slots_exact':True,'mesh_geometry_uv_exact':True,'scene_mesh_count':len(mesh),'shared_skin_master':body.node_tree.nodes['HS_SKIN_MASTER'].node_tree==head.node_tree.nodes['HS_SKIN_MASTER'].node_tree}
(R/'Blender_Material_Lab_Regression_Batch5.json').write_text(json.dumps(rep,indent=2));print(rep)
