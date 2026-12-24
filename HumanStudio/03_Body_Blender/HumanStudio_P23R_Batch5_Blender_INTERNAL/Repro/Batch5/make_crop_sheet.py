from pathlib import Path
import json
from PIL import Image,ImageDraw,ImageFont
P=Path(__file__).resolve().parent
q=json.loads((P/'Blender_Pose_Crop_Manifest.json').read_text())
W,H=288,344
im=Image.new("RGB",(4*W+58,H+96),(20,34,49));d=ImageDraw.Draw(im)
font="/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
f=ImageFont.truetype(font,17); ft=ImageFont.truetype(font,24)
d.text((15,12),"Human Studio  •  B5 Blender pose and neck QA",font=ft,fill=(236,241,246))
for i,row in enumerate(q):
 x=14+i*(W+10);z=Image.open(P/row['image']).convert("RGB").resize((W,H),Image.Resampling.LANCZOS)
 im.paste(z,(x,49));d.text((x+3,H+55),row['name'].replace('_',' '),font=f,fill=(221,238,247))
 d.text((x+3,H+74),f"head offset {row['head_dz_m']*1e3:+.1f} mm",font=f,fill=(138,180,195))
im.save(P/"B5_Blender_Head_Neck_Pose_QA.jpg",quality=92)
