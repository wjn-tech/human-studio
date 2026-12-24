"""Run: blender -b working-copy.blend --python-exit-code 1 --python test_body_lab_blender.py -- OUTPUT.json."""
from pathlib import Path
import json
import sys
from tempfile import TemporaryDirectory
import bpy
import numpy as np

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"blender_addon"))
import body_lab as lab
if not hasattr(bpy.types.Scene,"hs_body_lab"):
    lab.register()
s=bpy.context.scene
q=s.hs_body_lab
q.core_path=str(root)
model,manifest,canonical,nails,_=lab._runtime(s)
body=s.objects[manifest["body_name"]]
original=lab._vertices(body.data)
uv=lab._uv(body.data)
coords={name:lab._vertices(s.objects[name].data) for name in list(nails)+manifest["head_objects"]}
matrices={name:lab._matrix(s.objects[name]) for name in manifest["head_objects"]}
assert bpy.ops.hs_body_lab.refresh()=={"FINISHED"}
assert np.array_equal(lab._vertices(body.data),original)
bust_cms=[]
for u in (-1.,-.5,0.,.5,1.):
    q.bust_volume=u
    bpy.context.view_layer.update()
    expected,_=model.deform({"bust_volume":u})
    assert np.array_equal(lab._vertices(body.data),expected.astype(np.float32))
    assert np.array_equal(lab._uv(body.data),uv)
    assert all(np.array_equal(lab._vertices(s.objects[name].data),coords[name]) for name in manifest["head_objects"])
    bust_cms.append(lab.refresh_measurements(s,guides=False)["chest_circ"]*100)
assert all(l<r for l,r in zip(bust_cms,bust_cms[1:]))
assert bpy.ops.hs_body_lab.reset(key="bust_volume")=={"FINISHED"}
assert np.array_equal(lab._vertices(body.data),original)
q.height=.5
q.arm_length=.3
q.leg_length=.4
bpy.context.view_layer.update()
v,dz=model.deform(lab.slider_values(s))
assert np.array_equal(lab._vertices(body.data),v.astype(np.float32))
assert np.array_equal(lab._uv(body.data),uv)
for name in manifest["head_objects"]:
    assert np.array_equal(lab._vertices(s.objects[name].data),coords[name])
    assert np.max(np.abs(lab._matrix(s.objects[name])-matrices[name]- np.outer([0,0,dz,0],[0,0,0,1])))<1e-7
moved=sum(not np.array_equal(lab._vertices(s.objects[name].data),coords[name]) for name in nails)
assert moved>0
for name,(tri,bary,rest) in nails.items():
    expected=rest+np.sum((v.astype(np.float32).astype(float)-model.base)[tri]*bary[...,None],axis=1)
    assert np.array_equal(lab._vertices(s.objects[name].data),expected.astype(np.float32))
m=lab.refresh_measurements(s,guides=True)
guide=s.collection.children.get(lab._GUIDE_PREFIX)
assert guide and len(guide.objects)>0
guide_count=len(guide.objects)
q.size_param="height"
q.target_cm=m["height"]*100-.5
assert bpy.ops.hs_body_lab.solve()=={"FINISHED"}
size_error_mm=abs(model.measure(lab.slider_values(s))["height"]-q.target_cm/100)*1000
assert size_error_mm<=.31
assert bpy.ops.hs_body_lab.validate()=={"FINISHED"}
report=json.loads(bpy.data.texts["BodyLab_Quality.json"].as_string())
assert report["scene_index_count_and_uv_match"]
with TemporaryDirectory() as temp:
    temp=Path(temp)
    assert bpy.ops.hs_body_lab.export(filepath=str(temp/"test.json"))=={"FINISHED"}
    payload=json.loads((temp/"test.json").read_text())
    assert len(payload["sliders"])==12
    old=lab._preset_file
    try:
        lab._preset_file=lambda _scene:temp/"preset.json"
        assert bpy.ops.hs_body_lab.save_preset()=={"FINISHED"}
        assert bpy.ops.hs_body_lab.reset(key="height")=={"FINISHED"}
        assert q.height==0 and q.arm_length!=0
        assert bpy.ops.hs_body_lab.load_preset()=={"FINISHED"}
        assert payload["sliders"]==lab.slider_values(s)
    finally:
        lab._preset_file=old
assert bpy.ops.hs_body_lab.reset()=={"FINISHED"}
assert np.array_equal(lab._vertices(body.data),original)
assert np.array_equal(lab._uv(body.data),uv)
bpy.context.view_layer.update()
for name in coords:
    assert np.array_equal(lab._vertices(s.objects[name].data),coords[name])
for name in matrices:
    assert np.array_equal(lab._matrix(s.objects[name]),matrices[name])
assert bpy.ops.hs_body_lab.random()=={"FINISHED"}
assert any(lab.slider_values(s).values())
assert bpy.ops.hs_body_lab.reset()=={"FINISHED"}
assert np.array_equal(lab._vertices(body.data),original)
result={"blender":bpy.app.version_string,"source":Path(bpy.data.filepath).name,"vertices":len(original),"measurements":len(m),
    "guide_objects":guide_count,"nail_meshes_tested_and_exact_reset":len(nails),"nail_meshes_moved_in_this_pose":moved,"head_components_rigid_and_exact_reset":len(matrices),
    "size_target_error_mm":size_error_mm,"bust_slider_measured_girth_cm":bust_cms,"live_sliders":True,"exact_default_and_reset":True,"UV_remains_exact":True,
    "save_load_preset":True,"parameter_json":True,"seeded_random":True,"qa_operator_finished":True,"qa_shape_pass":report["pass"]}
if "--" in sys.argv:
    Path(sys.argv[sys.argv.index("--")+1]).write_text(json.dumps(result,indent=2))
print(json.dumps(result))
lab.unregister()
