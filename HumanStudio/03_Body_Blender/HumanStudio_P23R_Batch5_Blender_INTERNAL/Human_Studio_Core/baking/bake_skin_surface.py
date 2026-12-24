"""Cycles EMIT baking of authored shader. UV translation exists in this disposable process only."""
import bpy,sys,os,json,time
import numpy as np
from pathlib import Path
P=Path(__file__).resolve().parents[1]
stage=Path(os.environ.get('HS_SKIN_MAP_OUT',str(P/'staging/surface_maps')));stage.mkdir(parents=True,exist_ok=True)
args=sys.argv[sys.argv.index('--')+1:];channel=args[0];sz=int(args[1])
gname={'BaseColor':'Base Color','Roughness':'Roughness','RegionalMasks':'Region Preview'}[channel]
s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=1
s.cycles.use_denoising=False;s.render.bake.use_selected_to_active=False;s.render.bake.margin=12;s.render.bake.margin_type='EXTEND'
s.render.image_settings.file_format='PNG';s.render.image_settings.color_depth='8';s.view_settings.view_transform='Standard'
obj=next(o for o in s.objects if o.get('HS_material_actor') and o.name.startswith('Body Canonical'))
for q in s.objects:
 q.hide_render=(q!=obj);q.hide_viewport=(q!=obj)
 try:q.select_set(False)
 except RuntimeError:pass
obj.hide_set(False);obj.select_set(True);bpy.context.view_layer.objects.active=obj
mat=obj.data.materials[0];nt=mat.node_tree;g=nt.nodes['HS_SKIN_MASTER'];out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL')
e=nt.nodes.new('ShaderNodeEmission');nt.links.new(g.outputs[gname],e.inputs['Color']);nt.links.new(e.outputs[0],out.inputs['Surface'])
isdata=channel!='BaseColor';color='Non-Color' if isdata else 'sRGB'
l=obj.data.uv_layers['Body_UV_v14'].data
orig=np.empty(len(l)*2,dtype=np.float32);l.foreach_get('uv',orig);uv=orig.reshape(-1,2)
files=[];t=time.monotonic()
for i in range(1001,1012):
 off=np.array([(i-1001)%10,(i-1001)//10],dtype=np.float32)
 l.foreach_set('uv',(uv-off).ravel());obj.data.update()
 image=bpy.data.images.new('Bake Target',width=sz,height=sz,alpha=True,float_buffer=False,is_data=isdata)
 image.colorspace_settings.name=color
 node=nt.nodes.new('ShaderNodeTexImage');node.image=image;nt.nodes.active=node
 bpy.ops.object.bake(type='EMIT',uv_layer='Body_UV_v14')
 f=stage/f'Body_{channel}.{i}.png'
 image.filepath_raw=str(f);image.file_format='PNG';image.save()
 assert f.stat().st_size>5000,(i,f.stat().st_size)
 nt.nodes.remove(node);bpy.data.images.remove(image);files.append(f.name)
 print('BAKED_SURFACE',channel,i,flush=True)
l.foreach_set('uv',orig)
(stage/f'Surface_{channel}_Bake.json').write_text(json.dumps(dict(source='Human Studio procedural optical shader',kind=channel,colorspace=color,px=[sz,sz],uv='Body_UV_v14',method='Cycles emission output, no direct or indirect illumination',files=files,elapsed_s=time.monotonic()-t),indent=2)+'\n')
