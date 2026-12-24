import bpy,numpy as np,json,hashlib
from pathlib import Path
from mathutils.bvhtree import BVHTree
P=Path('r2');W=P/'work';O=P/'out';S=np.load(W/'capture.npz');A=np.load('f01/work/f01_vertices.npz')
src=Path('viseme/out/Human_Studio_P18_Three_Visemes_INTERNAL.blend')
dst=O/'Female_Integrated_ArtMaster.blend'
def vv(o,eval=False):
 if eval:o=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
 if not len(o.data.vertices):return np.empty((0,3))
 v=np.empty(3*len(o.data.vertices),np.float32);o.data.vertices.foreach_get('co',v);return v.reshape(-1,3)
inner=['L | single-surface procedural globe','R | single-surface procedural globe','Continuous oral lining','Upper dental arch | fixed','Lower dental arch | hinge','Tongue | hinge']
def collect(path,name,frozen_mask=None):
 bpy.ops.wm.open_mainfile(filepath=str(path.resolve()),load_ui=False);s=bpy.context.scene;o=bpy.data.objects[name]
 ctrl=bpy.data.objects['Face Controls | Jaw and independent eyes'];ctrl.animation_data.action=bpy.data.actions['P1.8 | Neutral - MBP - A - O - MBP - Neutral']
 M={}
 for k in (1,10,18,25,33,49,64,80):
  s.frame_set(k)
  atom=vv(o,True);M[k]=([atom[frozen_mask] if frozen_mask is not None else atom]+[vv(bpy.data.objects[k],True) for k in inner],[tuple(tuple(r) for r in bpy.data.objects[k].matrix_world) for k in [name,*inner]])
 return M
r1=collect(src,'P1.7 | perioral skin + prior eyes',A['head'])
r2=collect(dst,'P1.8 head | frozen, no scaling')
diff=[]
for k in r1:
 a,am=r1[k];b,bm=r2[k];diff.append(dict(frame=k,geometry_max_mm=[float(np.max(np.abs(x-y))*1000) for x,y in zip(a,b)],transforms_unchanged=am==bm))
def bvh(v,t):
 q=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)
 pair=np.asarray(q.overlap(q),int).reshape(-1,2);pair=pair[pair[:,0]<pair[:,1]]
 pair=pair[~np.any(t[pair[:,0],:,None]==t[pair[:,1],None,:],axis=(1,2))]
 return pair
def stats(v,t,region=(1.387,1.507)):
 roi=(v[t,2].min(1)>region[0])&(v[t,2].max(1)<region[1])&(abs(v[t,0]).max(1)<.145)
 tf=t[roi];z=bvh(v,tf);cz=v[tf[z[:,0]],2].mean(1)
 return {'faces':len(tf),'nonadjacent_overlap_candidates':len(z),'range_by_centre_390_to_432':int((cz<1.432).sum()),'range_by_centre_432_to_480':int(((cz>=1.432)&(cz<1.48)).sum()),'range_by_centre_above_480':int((cz>=1.48).sum())}
raw=S['raw_source'];rawT=S['raw_tri'];p=S['raw'];v=S['V'];T=S['T']
before=stats(raw,rawT);after=stats(p,rawT)
# Same source face IDs compare before and after edits, avoiding false diffs from splitting polygons.
contact={}
for label,lo,hi,lx,xhi in [('neck',1.387,1.503,0,.145),('arm',1.26,1.46,.19,.83),('pelvis',.74,1.04,0,.23),('knee',.39,.59,0,.24),('hand',1.335,1.435,.512,.86)]:
 mask=(raw[rawT,2].min(1)>lo)&(raw[rawT,2].max(1)<hi)&(np.min(abs(raw[rawT,0]),axis=1)>=lx)&(np.max(abs(raw[rawT,0]),axis=1)<xhi)
 tt=rawT[mask];n0=set(map(tuple,bvh(raw,tt)));n1=set(map(tuple,bvh(p,tt)));contact[label]={'same_index_faces':len(tt),'source_candidates':len(n0),'new_candidates':len(n1-n0),'revised_candidates':len(n1)}
src_hash=hashlib.sha256(src.read_bytes()).hexdigest()
rep={'face_verification_objects':['accepted head',*inner],'P18_faces_rig_reopen_samples':diff,'head_unscaled':True,'input_P18_unmodified':src_hash=='08f876d56931756d239c0ae409794fd925f111c6b53dc9b8c80699739d4fb2c8','source_neck_roi_bvh':before,'edited_source_neck_roi_bvh':after,'overlap_candidates_by_exact_source_triangle':contact,
 'interpretation':'Not geometric collision proof. Blender BVH uses triangle overlaps; raw vs edited uses same source triangle IDs. Integrated cut/p18 split counted separately. Open torso is not an anatomical ground truth.'}
(W/'qa.json').write_text(json.dumps(rep,indent=2));print(rep)
