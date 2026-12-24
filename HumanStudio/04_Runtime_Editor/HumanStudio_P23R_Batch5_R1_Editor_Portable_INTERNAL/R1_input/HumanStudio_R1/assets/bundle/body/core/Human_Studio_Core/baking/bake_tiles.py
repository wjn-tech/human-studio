"""Sequential UDIM bake avoiding simultaneous Cycles memory for 11 tiles.

Extract original polygons and corner attributes into disposable per-tile
targets. Stored UV coordinates on the production mesh are never edited. The
temporary UV difference is only a whole UDIM tile offset.
"""
from pathlib import Path
import json,sys,os,time
import numpy as np
import bpy

R=Path(__file__).resolve().parent
MASTER=Path(os.environ.get('HS_BAKE_MASTER',R.parents[2]/'p235/out/Female_Parametric_Master_v02b5.blend'))
bpy.ops.wm.open_mainfile(filepath=str(MASTER.resolve()),load_ui=False)
a,b=(bpy.data.objects[n] for n in ('Body Canonical | P2.1 v14 Long Arc Toe Ends','Body Art Master | R9 final axilla'))
s=bpy.context.scene
for o in s.objects:
 o.hide_render=o!=b
 try:o.hide_viewport=o!=b;o.hide_set(o!=b);o.select_set(False)
 except RuntimeError:pass
if b.name not in bpy.context.view_layer.objects:s.collection.objects.link(b)
b.hide_render=False;b.hide_viewport=False;b.hide_set(False)
s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=1
s.render.threads_mode='FIXED';s.render.threads=3
m=a.data
def arr(rows,prop,dtype,k):
 out=np.empty(len(rows)*k,dtype=dtype);rows.foreach_get(prop,out)
 return out.reshape((-1,k))
v=arr(m.vertices,'co',np.float32,3)
vs=arr(m.loops,'vertex_index',np.int32,1).ravel()
norm=arr(m.corner_normals,'vector',np.float32,3)
uv=arr(m.uv_layers.active.data,'uv',np.float32,2)
smooth=arr(m.polygons,'use_smooth',np.bool_,1).ravel()
lns=arr(m.polygons,'loop_total',np.int32,1).ravel()
starts=np.r_[0,np.cumsum(lns)]
tiles_xy=np.floor(uv[starts[:-1]]).astype(np.int32)
face_tiles=1001+tiles_xy[:,0]+10*tiles_xy[:,1]
typ=sys.argv[-2];n=int(sys.argv[-1])
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.color_depth='16'
s.view_settings.view_transform='Standard'
pattern='Body_TangentNormal_OpenGL' if typ=='NORMAL' else 'Body_AO'
work=R/f'_work_sequential_{typ}_{n}';work.mkdir(exist_ok=True)
q=s.render.bake;q.use_selected_to_active=True;q.cage_extrusion=.006;q.max_ray_distance=.013
q.margin=12 if n>=2048 else 8;q.margin_type='EXTEND';q.use_clear=True;q.normal_space='TANGENT'
q.normal_r='POS_X';q.normal_g='POS_Y';q.normal_b='POS_Z'
if typ=='AO':s.cycles.samples=24
job={}
only=os.environ.get('HS_BAKE_TILE','')
for udim in sorted(set(face_tiles.tolist())):
 if only and udim not in [int(x) for x in only.split(',')]:continue
 ids=np.flatnonzero(face_tiles==udim)
 polyloops=[np.arange(starts[j],starts[j+1]) for j in ids]
 li=np.concatenate(polyloops)
 tv=np.unique(vs[li])
 remap=np.full(len(v),-1,np.int32);remap[tv]=np.arange(len(tv))
 polys=[remap[vs[l]].tolist() for l in polyloops]
 bmesh=bpy.data.meshes.new('Temporary exact face subset')
 bmesh.from_pydata(v[tv].tolist(),[],polys);bmesh.update()
 bmesh.polygons.foreach_set('use_smooth',smooth[ids])
 bq=bmesh.uv_layers.new(name='Body_UV_v14')
 offset=tiles_xy[ids[0]]
 bq.data.foreach_set('uv',(uv[li]-offset).astype(np.float32,copy=False).ravel())
 bmesh.normals_split_custom_set(norm[li].tolist())
 assert len(bmesh.polygons)==len(ids) and len(bmesh.loops)==len(li)
 target=bpy.data.objects.new('Temporary bake tile',bmesh);s.collection.objects.link(target)
 target.matrix_world=a.matrix_world.copy()
 mat=bpy.data.materials.new('Temporary active image target');mat.use_nodes=True;bmesh.materials.append(mat)
 img=bpy.data.images.new('Bake Tile',width=n,height=n,alpha=False,float_buffer=True,is_data=True)
 img.colorspace_settings.name='Non-Color'
 tex=mat.node_tree.nodes.new('ShaderNodeTexImage');tex.image=img;mat.node_tree.nodes.active=tex
 b.select_set(True);target.select_set(True);bpy.context.view_layer.objects.active=target
 tm=time.monotonic();print('START',typ,n,udim,len(ids),flush=True)
 bpy.ops.object.bake(type=typ,uv_layer='Body_UV_v14')
 out=work/f'{pattern}.{udim}.png'
 img.filepath_raw=str(out);img.file_format='PNG';img.save()
 job[str(udim)]={'source_faces':len(ids),'corner_count':len(li),'resolution':n,'elapsed_s':time.monotonic()-tm,'bytes':out.stat().st_size}
 print('DONE',typ,udim,job[str(udim)],flush=True)
 bpy.data.objects.remove(target,do_unlink=True);bpy.data.meshes.remove(bmesh);bpy.data.materials.remove(mat);bpy.data.images.remove(img)
(R/f'_Cycles_Bake_{typ}_{n}.json').write_text(json.dumps(job,indent=2))
