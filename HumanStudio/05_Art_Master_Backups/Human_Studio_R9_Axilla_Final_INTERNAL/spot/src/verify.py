import bpy,numpy as np,json,hashlib
from pathlib import Path
P=Path('spot');W=P/'work';O=P/'out';D=np.load(W/'input.npz');V=D['V'];F=D['F']
names=['P1.8 head | frozen, no scaling','L | single-surface procedural globe','R | single-surface procedural globe','Continuous oral lining','Upper dental arch | fixed','Lower dental arch | hinge','Tongue | hinge']
frames=(1,10,18,25,33,49,64,80)
def xyz(m):
 n=np.empty(len(m.vertices)*3,np.float32);m.vertices.foreach_get('co',n);return n.reshape(-1,3)
def fit_collect(path):
 bpy.ops.wm.open_mainfile(filepath=str(path.resolve()),load_ui=False)
 s=bpy.context.scene;q=bpy.data.objects['Face Controls | Jaw and independent eyes'];q.animation_data.action=bpy.data.actions['P1.8 | Neutral - MBP - A - O - MBP - Neutral']
 res=[]
 for t in frames:
  s.frame_set(t);dep=bpy.context.evaluated_depsgraph_get()
  res.append([(xyz(o.data),tuple(tuple(k) for k in o.matrix_world)) for n in names for o in [bpy.data.objects[n].evaluated_get(dep)]])
 return res
old=Path('axilla/out/Female_Integrated_Axilla_Study.blend');new=O/'Female_Integrated_Axilla_Final.blend'
a=fit_collect(old);b=fit_collect(new)
for r0,r1 in zip(a,b):
 for l,r in zip(r0,r1):assert np.array_equal(l[0],r[0]) and l[1]==r[1]
m=bpy.data.objects['Body Art Master | R9 final axilla'].data
newV=xyz(m)
oldid=np.empty(len(newV),np.int32);m.attributes['R8_VERTEX_ID'].data.foreach_get('value',oldid)
flag=oldid>=0;assert np.array_equal(newV[flag],V[oldid[flag]])
P0=np.load(W/'patches.npz');remove=np.unique(np.concatenate([P0[q] for q in P0.files if q.endswith('_removed')]))
kept=F[~np.isin(np.arange(len(F)),remove)]
f=np.empty(len(m.polygons)*3,np.int32);m.polygons.foreach_get('vertices',f)
assert np.array_equal(oldid[f.reshape(-1,3)[:len(kept)]],kept)
report=O/'Bump_Report.json';j=json.loads(report.read_text())
sha=lambda q:hashlib.sha256(q.read_bytes()).hexdigest()
assert sha(old)==j['source_sha256']=='167882adbc23d47128544e511d0330d5816b6d292caafe062c366271a61e99d2'
assert sha(new)==j['output_sha256']
j['reopened']={'source_unmodified':True,'face_eyes_and_oral_geometry_and_transforms_bit_identical_at_frames':frames,'outside_patch_faces_retained_with_source_vertex_mapping_and_winding':True,'outside_bump_vertex_positions_identical':True}
report.write_text(json.dumps(j,indent=2)); print('Saved file QA passed.')
