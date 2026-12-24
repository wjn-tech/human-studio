import sys
from pathlib import Path
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build_v2_skin import render_views
root=Path(__file__).resolve().parent
render_views(root/'Renders',bpy.data.objects['Body Canonical | P2.1 v14 Long Arc Toe Ends'],bpy.data.objects['Head Canonical V2 | candidate | source-first'],bpy.data.objects['HS_V2_Neck | collar bridge'],800,64)
