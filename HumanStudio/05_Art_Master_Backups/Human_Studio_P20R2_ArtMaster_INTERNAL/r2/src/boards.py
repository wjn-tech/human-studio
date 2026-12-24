from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
P=Path('r2/out');F=P/'Final_Review_Views';A=P/'High_Resolution_Views'
board=Image.open(next(Path('f01/in').glob('*.png'))).convert('RGB')
FON='/usr/share/fonts/truetype/dejavu/DejaVuSans'
def font(z,b=False):return ImageFont.truetype(FON+('-Bold' if b else '')+'.ttf',z)
def make(name,title,sub,labels,rows,foot,cw=1000,ch=1110,preview=False):
 p=35; gap=14;l=len(labels);w=l*cw+2*p+(l-1)*gap;h=174+len(rows)*(ch+57)+72
 m=Image.new('RGB',(w,h),'#101720');d=ImageDraw.Draw(m)
 def tx(x,y,t,z=24,tag=False,c='#e8eff6'):d.text((x,y),t,font=font(z,tag),fill=c)
 tx(p,22,'HUMAN STUDIO  /  P2.0R2     •     SOURCE-BASED BODY / A–B REVIEW',22,True,'#7ad2bd')
 tx(p,58,title,48,True);tx(p,117,sub,23,False,'#a0b4c7')
 for k,ls in enumerate(rows):
  y=174+k*(ch+57)
  for i,rec in enumerate(ls):
   x=p+i*(cw+gap)
   d.rounded_rectangle((x,y,x+cw,y+ch+41),radius=10,fill='#1a2430',outline='#2b3c4c',width=1)
   if rec[0]=='ref':
    t=board.crop(rec[1]);fac=min((cw-14)/t.width,(ch-16)/t.height);t=t.resize((round(t.width*fac),round(t.height*fac)),Image.Resampling.LANCZOS)
   else:
    t=Image.open((F if rec[0]=='final' else A)/(rec[1]+'.png')).convert('RGB');t.thumbnail((cw-4,ch),Image.Resampling.LANCZOS)
   m.paste(t,(x+(cw-t.width)//2,y+(ch-t.height)//2));tx(x+14,y+ch+7,labels[i] + (' / '+rec[2] if len(rec)>2 else ''),24,True)
 tx(p,h-49,foot,23,False,'#a0b4c7')
 if preview:m.save(P/name,'JPEG',quality=94,subsampling=0)
 else:m.save(P/name,'PNG',compress_level=3)
 return m
# Coordinates in the received 1199×1312 artwork, no synthesized alternate angles.
views=['Front','Left','Back']
s=[(8,57,377,578),(392,57,528,578),(533,57,907,578)]
source=[]
for i,v in enumerate(views):
 source.append([('ref',s[i],v.upper()),('early','Source_Full_'+v,v.upper()),('early','F01_Full_'+v,v.upper()),('final','New_Full_'+v,v.upper())])
m=make('Body_Art_Comparison.png','Body master / Reference, source, F01 and new','Orthographic grayscale on all 3D meshes. Original 2D board shown as received; its material and projection cannot be re-lit.',
 ['01 DESIGN REFERENCE','02 ORIGINAL SOURCE','03 F01 HM08','04 NEW HIGH-POLY'],source,'The new high-poly body is a review prototype. Under-suit anatomy is inferred, not recovered truth.',cw=960,ch=1040)
make('Body_Art_Comparison_Preview.jpg','Body master / Front comparison','Source-based geometry, corrected armspan; 170 cm stature, original P1.8 head unscaled.',
 ['01 DESIGN REFERENCE','02 ORIGINAL SOURCE','03 F01 HM08','04 NEW HIGH-POLY'],[source[0]],'Full-size orthographic and 45-degree views included in the render package.',cw=600,ch=691,preview=True)
nh=['Front','Left','Back','Left45']
rows=[[('early','Source_Neck_'+k,k.upper()),('early','F01_Neck_'+k,k.upper()),('final','New_Neck_'+k,k.upper())] for k in nh]
make('Neck_Art_Comparison.png','Full neck anatomy / Matched views','Same orthographic cameras. The approved P1.8 upper head is not scaled or reshaped.',
 ['01 ORIGINAL SOURCE','02 PRIOR HM08 JOIN','03 NEW SOURCE-BASED NECK'],rows,'New neck uses native high-poly neck anatomy down to the clavicles; dynamic or sculpt sign-off not claimed.',cw=959,ch=877)
make('Neck_Art_Comparison_Preview.jpg','Full neck anatomy / Side and back','Compare shape across the entire neck and shoulders, not only at the join.',
 ['01 ORIGINAL SOURCE','02 PRIOR HM08 JOIN','03 NEW SOURCE-BASED NECK'],rows[1:3],'294 shared upper vertices • Seam gap 0 mm • Rest pose only',cw=646,ch=620,preview=True)
make('Gray_Training_Suit_Review.jpg','Gray training-wear / Silhouette','Original design board and new static outer-shell study. Same new body; no garment fitting pipeline.',
 ['01 DESIGN REFERENCE','02 NEW FRONT','03 NEW LEFT','04 NEW BACK'],
 [[('ref',s[0]),('final','Suit_Full_Front'),('final','Suit_Full_Left'),('final','Suit_Full_Back')]],
 'Training-wear surface derived from original source; not a finished garment.',cw=600,ch=690,preview=True)
