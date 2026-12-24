"""World-space plan-view silhouettes with no shading dependency."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from scipy.ndimage import binary_erosion,binary_dilation,distance_transform_edt
import numpy as np,json
W=Path('v14/work');O=Path('v14/out');D0=np.load('v14/in/000/v13/work/v13_final_state.npz')
import sys
mode=sys.argv[-1] if len(sys.argv)>1 else 'bold'
D1=np.load(W/(mode+'_static.npz'));G=20
FNT='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
def font(z):return ImageFont.truetype(FNT,z)
def mask(a,s):
 v=a['v']*1000;f=a['tri']; f=f[((v[f,0]*s>93)&(v[f,1]<-90.)&(v[f,2]<32)).any(1)]
 w,h=86*G,46*G;im=Image.new('L',(w,h),0);d=ImageDraw.Draw(im)
 for t in f:
  p=v[t];y=p[:,1]
  x=p[:,0]*s-94.0
  if y.min()>-96 or x.max()<0 or x.min()>86:continue
  qs=[(float(u*G),float((-96-k)*G)) for u,k in zip(x,y)]
  d.polygon(qs,fill=1)
 return np.asarray(im).astype(bool)
im=Image.new('RGB',(1960,860),'#111C28');d=ImageDraw.Draw(im)
d.text((36,30),'HUMAN STUDIO / v14 Toes Curved Thread',font=font(43),fill='#EBF5FD');d.text((39,103),'Same top-of-the-vertical coordinates to ratio, without materials, lights or visualization of shapes。',font=font(22),fill='#B2C8DA')
d.line((37,154,1920,154),fill='#42586E',width=2)
d.line((40,823,86,823),fill='#FF997D',width=4);d.text((94,806),'v13 Original contour',font=font(21),fill='#DCDBE0')
d.line((275,823,321,823),fill='#6CF4E4',width=4);d.text((329,806),'v14 New contour',font=font(21),fill='#DCDBE0')
qr={}
for i,(sign,label) in enumerate([(1,'Left foot.'),(-1,'Right foot.')]):
 a,b=[mask(x,sign) for x in (D0,D1)]
 A=a^binary_erosion(a);B=b^binary_erosion(b)
 # Disregard the top clipping line and all non-target foot regions.
 roi=(np.arange(a.shape[0])[:,None]>4*G)&(np.arange(a.shape[1])[None,:]>28*G)
 gg=np.r_[distance_transform_edt(~A)[B&roi],distance_transform_edt(~B)[A&roi]]/G
 qr[label]={'grid_spacing_mm':1/G,'bidirectional_outline_distance_mm_P50_P95_Max':np.quantile(gg,[.50,.95,1]).tolist()}
 c=np.zeros((*a.shape,3),np.uint8);c[:]=[17,28,40];c[a|b]=[42,63,83]
 c[b&~a]=[24,121,118];c[a&~b]=[123,81,77]
 aa=binary_dilation(A,iterations=2);bb=binary_dilation(B,iterations=2)
 c[aa]=[255,153,125];c[bb]=[108,244,228];c[aa&bb]=[153,181,197]
 x=50+i*971;y=240
 q=Image.fromarray(c);q.thumbnail((890,485),Image.Resampling.LANCZOS);im.paste(q,(x,y));d.text((x,178),label,font=font(28),fill='#83E7E1')
 # scale bar uses actual rendering/skew-free horizontal width.
 end=x+q.width*(10/86);d.line((x,int(y+q.height+24),int(end),int(y+q.height+24)),fill='#DCEAF5',width=3)
 d.text((int(end)+10,y+q.height+9),'10 mm',font=font(20),fill='#BDD1E2')
 d.text((x,y+q.height+60),f"The biggest difference in the outer four-toe contours. {qr[label]['bidirectional_outline_distance_mm_P50_P95_Max'][2]:.1f} mm",font=font(20),fill='#BFD5E5')
im.save(O/'P21_v14_Bilateral_Toe_Tip_Outline_Overlay.jpg',quality=96)
(O/'Toe_Outline_Comparison_v14.json').write_text(json.dumps(qr,ensure_ascii=False,indent=2))
print(qr)
