from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import os,sys,json,zipfile,numpy as np,hashlib
P=Path('v14');W=P/'work';O=P/'out';I=P/'in/000';V=O/'Views'
os.environ['HS_UV_SOURCE']=str(W/'bold_static.npz');sys.path.insert(0,'v14/in/002/v09/src')
from uvcore import UV,FUV,overlap,quality
q=overlap(UV);det,s,r=quality(UV);ui=UV[FUV];ui=ui-np.floor(ui.mean(1))[:,None,:]
assert not len(q) and not (det<=0).any() and not ((ui<0)|(ui>1)).any(),(len(q),sum(det<=0))
a=O/'Toe_Arc_Static_QA_v14_bold.json';r=json.loads(a.read_text());r['new_cap_UV_tile']=1011;r['UV_positive_area_overlaps']=0;r['UV_flips_or_degenerate_triangles']=0;r['outside_new_charts_original_UV_retained']=True;r['global_static_BVH_intersection_candidates']=0
r['exact_v13_source_sha256']=hashlib.sha256((I/'Female_Integrated_Canonical_v13_Toe_Corners_INTERNAL.blend').read_bytes()).hexdigest()
r['measured_tip_geometry']=json.loads((W/'bold_Loft_Parameters.json').read_text())
a.write_text(json.dumps(r,indent=2))
font=lambda t:ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',t)
im=Image.new('RGB',(1920,1640),'#101C28');d=ImageDraw.Draw(im)
d.text((34,32),'HUMAN STUDIO  /  v14 Second, third toe long arc',font=font(46),fill='#E9F5FE')
d.text((37,104),'Same flight space, no change in scale.。v14 Repaint the corner of the front end without chubby or shorting the whole toe.。',font=font(23),fill='#B6D0DF')
d.line((36,160,1880,160),fill='#426176',width=2)
for j,(s,cn,m) in enumerate([('L','Left foot.','Top'),('R','Right foot.','Top'),('L','Left foot.','Angle')]):
 y=220+j*450
 for i,(case,label) in enumerate([('V13','v13 Before the repairs'),('bold','v14 Fix it.')]):
  x=35+i*945
  p=Image.open(V/f'{case}_{s}_{m}.png');w,h=p.size
  z=(.06,.258,.94,.755) if m=='Top' else (.06,.277,.94,.78)
  p=p.crop(tuple(int(u*t) for u,t in zip(z,(w,h,w,h))));p.thumbnail((900,407),Image.Resampling.LANCZOS);im.paste(p,(x+(900-p.width)//2,y))
  d.text((x+60,y-38),f'{label}   {cn}{"Topview" if m=="Top" else "& Slash Forward Vision"}',font=font(22),fill='#7DF0E0' if i else '#C0CFE2')
im.save(O/'P21_v14_Toe_Tip_Long_Arc_Matched_Camera_Comparison.jpg',quality=94,optimize=True)
lic=json.loads((I/'LICENSE_REGISTRY.json').read_text());lic['scope']+=' P2.1 v14 source-derived eight small toe silhouette revisions; four second/third toe cap meshes authored in local scripts; no outside art or paid tools.';(O/'LICENSE_REGISTRY.json').write_text(json.dumps(lic,indent=2,ensure_ascii=False))
(O/'P21_v14_Toe_Tip_Long_Arc_Revision.md').write_text("""# Human Studio · v14 Toes long.

v13 The back angle is smaller. This time, the front end of the second and third toes is resurfaced, the real link is preserved, and the angles are pulled up, and the vertical front of the toes is followed. v13。Fourth, fifth toe makes smaller fine-tunes, with the big toe, toe root, toe-toe and other parts of the person. Eight separate pieces of deck keep the size and outer contour of the surface and re-coup with the new toe.。

Draw a contours of contours with the same positive coordinates, and exclude the effects of light and materials. Keep the toes split, with eight toes sews measured in the air, and the static body does not detect non-neighbored punctures. UDIM 1011，Other UV The angle follows the previous coordinates, and no overlap was found in the precision triangulation. Internal static review assets, unfreezed, unbroken, undisturbed, undisturbed, undisturbed, undisturbed, undisturbed.。

Recover: From delivery v13 ZIP Middle integration Blender Documentation v13_final_state.npz。Script Order arcwarp.py、arcwarp_check.py，And then... loft.py bold、Blender Backstage. deploy.py -- bold、render.py -- V13 / bold、check.py -- bold、outline.py bold、package.py。UV Test Dependency v09 Package uvcheck.cpp and uvcore.py。Keep old version unoverrided。
""")
archive=O/'Human_Studio_P21_v14_Toe_Long_Arcs_INTERNAL.zip'
needed=['Female_Integrated_Canonical_v14_Long_Arc_bold_INTERNAL.blend','Nail_Anchors_v14_bold.json','Neck_Interface_v14_bold.json','Toe_Arc_Static_QA_v14_bold.json','Toe_Outline_Comparison_v14.json','LICENSE_REGISTRY.json','P21_v14_Toe_Tip_Long_Arc_Revision.md','P21_v14_Toe_Tip_Long_Arc_Matched_Camera_Comparison.jpg','P21_v14_Bilateral_Toe_Tip_Outline_Overlay.jpg']
code=['arcwarp.py','arcwarp_check.py','loft.py','deploy.py','render.py','check.py','outline.py','package.py']
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
 for f in needed:z.write(O/f,f)
 for f in sorted(V.glob('*.png')):
  if f.name.startswith(('V13','bold')):z.write(f,f.relative_to(O))
 for n in code:z.write(P/'src'/n,P/'src'/n)
 for n in ['bold_Loft_Parameters.json','ArcWarp_Parameters.json','bold_static.npz']:
  p=W/n;z.write(p,p)
with zipfile.ZipFile(archive) as z:assert z.testzip() is None
print(archive,archive.stat().st_size)
