"""Pull the R9 head out of HS_Figure.blend: faces, materials, all shape keys, driver values for the four refined faces and the 12 characters."""
import os,sys,bpy,numpy as np,json
R=os.environ['HS_ROOT'];sys.path[:0]=[R+'/10_Head_Body',R+'/11_Rig_R5']
bpy.ops.wm.open_mainfile(filepath=R+'/10_Head_Body/HS_Figure.blend',use_scripts=False)
f=bpy.data.objects['HS_Face'];m=f.data;K=m.shape_keys.key_blocks;fp=bpy.data.objects['FACE_PANEL']
get=lambda d,a,k,t=np.float32:(lambda x:(d.foreach_get(a,x),x)[1])(np.empty(len(d)*k,t)).reshape(-1,k) if k>1 else (lambda x:(d.foreach_get(a,x),x)[1])(np.empty(len(d)*k,t))
B=get(K[0].data,'co',3).astype(float);names=[k.name for k in K];D=np.stack([get(k.data,'co',3) for k in K]).astype(np.float32)-B.astype(np.float32)
F=np.full((len(m.polygons),max(len(p.vertices) for p in m.polygons)),-1);[F.__setitem__((i,slice(0,len(p.vertices))),p.vertices[:]) for i,p in enumerate(m.polygons)]
mat=get(m.polygons,'material_index',1,np.int32);hm=[x.name if x else '' for x in m.materials];rig=bpy.data.objects['HS_FaceRig (helper, keep)'];print('MATS',hm,[x.name for x in rig.data.materials])
def vals():
    bpy.context.view_layer.update();return np.array([k.value for k in m.shape_keys.evaluated_get(bpy.context.evaluated_depsgraph_get()).key_blocks] if hasattr(m.shape_keys,'evaluated_get') else [k.value for k in K])
st={};init={k:fp[k] for k in fp.keys() if isinstance(fp[k],(int,float))}
def setp(d):
    for k,v in {**init,**d}.items():fp[k]=type(fp[k])(v) if isinstance(fp[k],(int,float)) else v
    fp.update_tag()
st['start']=vals()
import importlib.util
q=importlib.util.spec_from_file_location('hs_face_lab',R+'/01_Face_R9/hs_face_lab.py');lab=importlib.util.module_from_spec(q);q.loader.exec_module(lab)
print('PANEL',{k:v for k,v in init.items() if v})
def person(who):
    for k,x in init.items():fp[k]=x
    if isinstance(who,int):
        for i,n in enumerate(('Base','Face1','Face2','Face3','Face4')):fp['Preset_'+n]=float(i==who)
    else:lab.load_character(json.loads(open(who).read()))
    if 'Refine' in fp.keys():fp['Refine']=1.
    fp.update_tag();return vals()
import glob,os
for i in range(5):st[f'face{i}']=person(i)
for p in sorted(glob.glob(R+'/01_Face_R9/characters/*.json')):st[os.path.basename(p)[:-5]]=person(p)
print('STATES',list(st),[round(float(np.abs(x).sum()),2) for x in st.values()])
A=bpy.data.objects['HS_Head_Anchor'].matrix_world;print('ANCHOR',[list(map(lambda x:round(x,4),r)) for r in A])
np.savez_compressed('head.npz',B=B,D=D,names=np.array(names),F=F,mat=mat,hm=np.array(hm),states=np.stack(list(st.values())),snames=np.array(list(st)),neck=get(m.attributes['HS_Neck'].data,'value',1),native=get(m.attributes['native_index'].data,'value',1,np.int32),rigmat=get(rig.data.polygons,'material_index',1,np.int32))
print('OK',B.shape,D.shape)
g=lambda n:get(m.attributes[n].data,'value',1);np.savez('attr.npz',browtint=g('browtint'),scalp=g('scalp'),crease=g('crease_vert'),plain=g('plain'))
uv=get(m.uv_layers.active.data,'uv',2);np.savez('lines_uv.npz',uv=uv,vi=get(m.loops,'vertex_index',1,np.int32),mat=mat,ls=np.array([tuple(p.loop_indices) for p in m.polygons],object))
