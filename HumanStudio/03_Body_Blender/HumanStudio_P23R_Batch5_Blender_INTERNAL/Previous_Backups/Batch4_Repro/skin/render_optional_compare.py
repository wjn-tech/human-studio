import sys
from pathlib import Path
import bpy
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
from build_v2_skin import render_views
files=[('ProceduralDefault',root.parent/'delivery/Female_Integrated_Master_V2_Batch4.blend'),('OptionalInternalNormal',root/'Female_Integrated_Master_V2_Batch4_OptionalInternalNormal.blend')]
for tag,file in files:
 bpy.ops.wm.open_mainfile(filepath=str(file))
 render_views(root/'OptionalNormal_Comparison',bpy.data.objects['Body Canonical | P2.1 v14 Long Arc Toe Ends'],bpy.data.objects['Head Canonical V2 | candidate | source-first'],bpy.data.objects['HS_V2_Neck | collar bridge'],760,40,[(tag,45)])
