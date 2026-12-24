"""Safely add semantic FLOAT/POINT attributes to approved V2 canonical head.
No geometry/material/UV writes. Can import attach_fields() or use CLI on a copy.
CLI: blender -b INPUT.blend --python attach_head_fields_blender.py -- --output NEW.blend
"""
import bpy, pathlib,hashlib,json,numpy as np,sys,argparse
D=pathlib.Path(__file__).resolve().parent
def mesh_fingerprint(o):
 m=o.data;v=np.empty(len(m.vertices)*3,np.float32);m.vertices.foreach_get('co',v)
 counts=np.empty(len(m.polygons),np.int32);m.polygons.foreach_get('loop_total',counts)
 flat=np.empty(len(m.loops),np.int32);m.loops.foreach_get('vertex_index',flat)
 uv=np.empty(len(m.loops)*2,np.float32);m.uv_layers.active.data.foreach_get('uv',uv)
 return {'vertexCount':len(m.vertices),'faceCount':len(m.polygons),'positionSHA256':hashlib.sha256(v.tobytes()).hexdigest(),'topologySignature':hashlib.sha256(counts.astype('<u4').tobytes()+flat.astype('<u4').tobytes()).hexdigest(),'uvSHA256':hashlib.sha256(uv.tobytes()).hexdigest()}
def attach_fields(head=None,npz_path=None,spec_path=None,reference_meta=None,prefix='HS_V2_sem_'):
 head=head or next(o for o in bpy.data.objects if o.name.startswith('Head Canonical V2'))
 npz_path=pathlib.Path(npz_path or D/'Head_Region_Weights_V2.npz')
 spec_path=pathlib.Path(spec_path or D/'Head_Region_Weights_Spec_V2.json')
 reference_meta=pathlib.Path(reference_meta or D/'Approved_Head_Geometry_Metadata.json')
 spec=json.load(open(spec_path));meta=json.load(open(reference_meta));ref=next(v for k,v in meta['objects'].items() if k.startswith('Head Canonical V2'))
 before=mesh_fingerprint(head)
 expected={'vertexCount':ref['vertices'],'faceCount':ref['faces'],'positionSHA256':ref['positionsSha256'],'topologySignature':ref['topologySignature'],'uvSHA256':ref['uvSha256']}
 assert before==expected and before['topologySignature']==spec['topologySignature'],'Head asset differs from exact approved canonical geometry/topology/UV'
 m=head.data;fields=np.load(npz_path,allow_pickle=False);assert set(fields.files)==set(spec['fields'])
 # Preflight every requested attribute before any write. Existing material
 # attributes are untouched; collisions with a non-identical value abort.
 prepared=[];identical=[]
 for key in fields.files:
  name=prefix+key;a=fields[key]
  assert a.dtype==np.float32 and a.shape==(before['vertexCount'],) and np.isfinite(a).all() and np.min(a)>=0 and np.max(a)<=1
  old=m.attributes.get(name)
  if old is None:prepared.append((name,a));continue
  assert old.domain=='POINT' and old.data_type=='FLOAT' and len(old.data)==len(a),'Existing semantic attr incompatible '+name
  old_values=np.empty(len(a),np.float32);old.data.foreach_get('value',old_values)
  assert np.array_equal(a,old_values),'Existing semantic attr differs; no override '+name
  identical.append(name)
 material_slots=[x.name if x else None for x in m.materials]
 for name,a in prepared:
  layer=m.attributes.new(name=name,type='FLOAT',domain='POINT')
  layer.data.foreach_set('value',np.ascontiguousarray(a))
  check=np.empty(len(a),np.float32);layer.data.foreach_get('value',check);assert np.array_equal(a,check)
 assert before==mesh_fingerprint(head)
 assert material_slots==[x.name if x else None for x in m.materials]
 return {'status':'PASS','sourceFingerprint':before,'added':len(prepared),'identicalExisting':len(identical),'prefix':prefix,'attributeNames':[prefix+k for k in fields.files],'materialSlotsUnchanged':True,'geometryAndUVUnchanged':True,'weightsSHA256':hashlib.sha256(npz_path.read_bytes()).hexdigest()}
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--output');args=ap.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
 original=pathlib.Path(bpy.data.filepath).resolve()
 result=attach_fields()
 if args.output:
  target=pathlib.Path(args.output).resolve();assert target!=original,'Never overwrite source'
  bpy.context.preferences.filepaths.save_version=0
  bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
 print('ATTACH',json.dumps(result),flush=True)
 (D/'Head_Fields_Attach_Test.json').write_text(json.dumps(result,indent=2)+'\n')
