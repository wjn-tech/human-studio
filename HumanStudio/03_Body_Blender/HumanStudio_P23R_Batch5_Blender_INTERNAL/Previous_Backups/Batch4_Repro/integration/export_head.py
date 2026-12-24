import bpy,json
from pathlib import Path
R=Path(__file__).resolve().parent;D=R.parent/'delivery'
a=set(json.loads((D/'Human_Studio_Core/canonical/manifest.json').read_text())['head_objects'])
for o in list(bpy.data.objects):
 if o.type in ('CAMERA','LIGHT'):continue
 if o.name not in a:bpy.data.objects.remove(o,do_unlink=True)
bpy.data.orphans_purge(do_local_ids=True,do_linked_ids=False,do_recursive=True)
bpy.context.scene['HS_head_status']='Static V2 Batch4 head material and semantic candidate, standalone. Not a rigged/animated face.'
bpy.ops.wm.save_as_mainfile(filepath=str(D/'Female_Head_Canonical_V2_Batch4.blend'),compress=True)
assert {o.name for o in bpy.context.scene.objects if o.type in ('MESH','EMPTY')}==a
print('Standalone V2 head actors:',len(a))
