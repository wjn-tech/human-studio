import bpy,sys,json,numpy as np,hashlib,time
from pathlib import Path
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parent;D=R.parent.parent/'B5_input/B4';CORE=D/'Human_Studio_Core'
sys.path.insert(0,str(CORE/'blender_addon'))
import body_lab as lab
lab.register();s=bpy.context.scene;s.hs_body_lab.core_path=str(CORE);s.hs_body_lab.live_quality=False
model,manifest,canonical,nails,ident=lab._runtime(s);body=s.objects[manifest['body_name']];head=s.objects[manifest['head_name']]
neck=next(o for o in s.objects if o.name.startswith('HS_V2_Neck | collar'))
actors=[s.objects[n]for n in manifest['head_objects']];orig=lab._vertices(body.data).copy();uv=lab._uv(body.data).copy()
orig_faces=lab._faces(body.data) if hasattr(lab,'_faces') else np.array([i.vertex_index for i in body.data.loops],np.int32);orig_counts=np.array([x.loop_total for x in body.data.polygons],np.int32)
coords={o.name:lab._vertices(o.data).copy()for o in actors if o.type=='MESH'};mats={o.name:lab._matrix(o)for o in actors}
mp=json.load(open(D/'Neck_Interface_V2.json'))['mapping']
def world(o):
 a=lab._vertices(o.data).astype(float);m=lab._matrix(o);return a@m[:3,:3].T+m[:3,3]
def tri(o):
 o.data.calc_loop_triangles();return np.array([t.vertices[:] for t in o.data.loop_triangles],np.int32)
T=tri(head);B=tri(body);N=tri(neck)
hs=np.isin(T,mp['head']['source']).any(1);bs=np.isin(B,mp['body']['source']).any(1);nh=np.isin(N,mp['head']['connector']).any(1);nb=np.isin(N,mp['body']['connector']).any(1)
def tree(v,t):return BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)
def check(p,strict=False):
 expected,h=model.deform({k:float(np.float32(a))for k,a in p.items()});lab.set_params(s,p,symmetry_locked=False);bpy.context.view_layer.update()
 assert np.array_equal(lab._vertices(body.data),expected.astype(np.float32))
 assert np.array_equal(lab._uv(body.data),uv)
 assert np.array_equal(np.array([i.vertex_index for i in body.data.loops],np.int32),orig_faces)
 assert np.array_equal(np.array([x.loop_total for x in body.data.polygons],np.int32),orig_counts)
 assert all(np.array_equal(lab._vertices(o.data),coords[o.name])for o in actors if o.type=='MESH')
 for o in actors:
  m=mats[o.name].copy();m[2,3]+=h;assert np.max(abs(lab._matrix(o)-m))<1.5e-7
 dv=expected.astype(np.float32).astype(float)-model.base.astype(float)
 for n,(tr,bary,rest) in nails.items():
  target=rest+np.sum(dv[tr]*bary[...,None],axis=1);assert np.array_equal(lab._vertices(s.objects[n].data),target.astype(np.float32))
 wh,wb,wn=world(head),world(body),world(neck)
 gap={k:float(np.linalg.norm(a[mp[k]['source']]-wn[mp[k]['connector']],axis=1).max()*1e3)for k,a in [('head',wh),('body',wb)]}
 assert max(gap.values())<.001
 ne=float(s['_hs_v2_neck_max_normal_error_deg']);assert ne<.15
 row={'sliders':p,'gap_mm':gap,'normal_sync_deg':ne}
 if strict:
  bh=tree(wh,T);bb=tree(wb,B);bn=tree(wn,N)
  cross={'head_body':len(bh.overlap(bb)),'head_neck_away':sum(not(hs[i] and nh[j])for i,j in bh.overlap(bn)),'body_neck_away':sum(not(bs[i] and nb[j])for i,j in bb.overlap(bn))}
  assert not any(cross.values()),cross
  row['cross']=cross
 return row
params=[{}]+[{k:a}for k in model.params for a in [-1.,1.]]+[{'height':.7,'shoulder_width':-.6},{'neck_length':.6,'neck_width':.5,'neck_depth':-.4},{'torso_length':.6,'rib_length':.3,'body_width':.3},{'height':-.6,'shoulder_width':.6,'neck_depth':.3},{'leg_length':.6,'torso_length':-.4}]
results=[check(p)for p in params]
stricts=[{}, {'height':-.65}, {'height':.65}, {'neck_length':-.75}, {'neck_length':.75}, {'neck_width':-.75}, {'neck_width':.75}, {'neck_depth':-.75}, {'neck_depth':.75}, {'torso_length':.6,'shoulder_width':.54,'neck_length':-.42}, {'torso_length':-.6,'shoulder_width':-.54,'neck_width':.46}, {'height':.52,'neck_depth':.58,'shoulder_width':.48}]
strict=[check(p,True)for p in stricts]
lab.set_params(s,{},symmetry_locked=True);bpy.context.view_layer.update()
assert np.array_equal(lab._vertices(body.data),orig) and np.array_equal(lab._uv(body.data),uv)
for o in actors:
 assert np.array_equal(lab._matrix(o),mats[o.name])
 if o.type=='MESH':assert np.array_equal(lab._vertices(o.data),coords[o.name])
measurement_replay=[]
for p in stricts:
 lab.set_params(s,p,measure=True,symmetry_locked=False);bpy.context.view_layer.update()
 values=lab.slider_values(s)
 ref=model.measure(values)
 actual=lab._MEASUREMENTS[s.as_pointer()]
 assert set(ref)==set(actual)
 keys=[k for k,a in actual.items() if np.isfinite(a)]
 assert all(np.isfinite(ref[k])==np.isfinite(actual[k]) for k in ref)
 err=max(abs(ref[k]-actual[k]) for k in keys)
 assert err<1.e-9
 measurement_replay.append({'sliders':p,'fields':len(ref),'finite':len(keys),'cache_to_engine_error_si':err})
lab.set_params(s,{},symmetry_locked=True);bpy.context.view_layer.update()
assert np.array_equal(lab._vertices(body.data),orig)
report={'parameters':len(model.params),'topology_and_uv_exact_each_state':True,'head_local_coordinate_buffers_exact_each_state':True,'body_and_head_transform_parity_each_state':True,'nail_attachments_compared_each_state':len(nails),'measurement_replay':measurement_replay,'accepted_states':len(results),'strict_geometry_states':len(strict),'all_pass':True,'exact_neutral_reset':True,'max_gap_mm':max(max(r['gap_mm'].values())for r in results+strict),'max_render_normal_error_deg':max(r['normal_sync_deg']for r in results+strict),'cases':results,'strict_cases':strict}
(R/'Blender_Body_Regression_Batch5.json').write_text(json.dumps(report,indent=2));print({k:v for k,v in report.items()if k not in ('cases','strict_cases')},flush=True)
s.hs_body_lab.core_path='//Human_Studio_Core';s.hs_body_lab.live_quality=True
# No test-scene writes; delivery already saved neutral.
