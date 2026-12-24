"""Arrange actual same-view Cycles renders; do not change original pixels."""
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np,json,hashlib
root=Path(__file__).resolve().parent/'OptionalNormal_Comparison'
a=root/'V2_Skin_ProceduralDefault.png';b=root/'V2_Skin_OptionalInternalNormal.png'
ims=[Image.open(x).convert('RGB') for x in (a,b)]
assert ims[0].size==ims[1].size
w,h=ims[0].size
board=Image.new('RGB',(2*w,h+48),(26,27,29));d=ImageDraw.Draw(board)
for j,(im,title) in enumerate(zip(ims,['Procedural default','Optional internal-only V2 tangent normal (0.25)'])):
 board.paste(im,(j*w,48));d.text((j*w+14,16),title,fill=(240,240,240))
board.save(root/'V2_OptionalNormal_SameLight_Comparison.jpg',quality=94)
x,y=(np.asarray(im,dtype=np.float32)/255 for im in ims);delta=np.abs(x-y)
report={'rendered':'actual Blender Cycles images; same 45 angle/ortho/camera/light/samples=40/seed=42; no imagegen or per-image corrections','default_file':a.name,'optional_file':b.name,'resolution':list(ims[0].size),'sha256s':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (a,b)},'mean_absolute_display_rgb_delta':float(delta.mean()),'rms_display_rgb_delta':float(np.sqrt(((x-y)**2).mean())),'note':'Rendered pixel difference includes path-tracing stochastic effects and material responses; not a production geometry or perceptual validation metric. Optional branch for internal art review only.'}
(root/'Comparison_Pixel_Report.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
