from PIL import Image,ImageDraw,ImageOps
from pathlib import Path
P=Path(__file__).parent
files=['Head_V2_Normal_OpenGL.png','Head_V2_BakeConfidence.png','Head_V2_Displacement_Diagnostic.png','Head_V2_Source_BaseColor_INTERNAL.png']
lab=['Tangent normal | OpenGL, neutral where excluded','Confidence | white = high, black = excluded','Signed displacement | diagnostic, contrast stretched','Original base color | INTERNAL / unknown provenance']
out=Image.new('RGB',(1024,1090), '#1c2026')
d=ImageDraw.Draw(out)
for i,(n,t) in enumerate(zip(files,lab)):
 a=Image.open(P/n); x=i%2*512;y=i//2*545
 if i==2:
  a=a.point(lambda p:(p-30000)*.06).convert('RGB')
 elif a.mode=='RGBA':
  b=Image.new('RGBA',a.size,'#292d34');b.alpha_composite(a);a=b.convert('RGB')
 else:a=a.convert('RGB')
 a.thumbnail((480,480));out.paste(a,(x+16,y+35));d.text((x+16,y+10),t,fill='#f7f7f7')
out.save(P/'Head_V2_Atlas_QA.jpg',quality=93)
