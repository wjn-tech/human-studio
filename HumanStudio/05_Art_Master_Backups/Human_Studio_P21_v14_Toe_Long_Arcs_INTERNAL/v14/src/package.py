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
d.text((34,32),'HUMAN STUDIO  /  v14 第二、第三趾长弧',font=font(46),fill='#E9F5FE')
d.text((37,104),'相同机位，不改尺度。v14 重新铺面修前端两侧的方角，不把整根趾加胖或缩短。',font=font(23),fill='#B6D0DF')
d.line((36,160,1880,160),fill='#426176',width=2)
for j,(s,cn,m) in enumerate([('L','左脚','Top'),('R','右脚','Top'),('L','左脚','Angle')]):
 y=220+j*450
 for i,(case,label) in enumerate([('V13','v13 修前'),('bold','v14 修后')]):
  x=35+i*945
  p=Image.open(V/f'{case}_{s}_{m}.png');w,h=p.size
  z=(.06,.258,.94,.755) if m=='Top' else (.06,.277,.94,.78)
  p=p.crop(tuple(int(u*t) for u,t in zip(z,(w,h,w,h))));p.thumbnail((900,407),Image.Resampling.LANCZOS);im.paste(p,(x+(900-p.width)//2,y))
  d.text((x+60,y-38),f'{label}   {cn}{"顶视" if m=="Top" else "斜前视"}',font=font(22),fill='#7DF0E0' if i else '#C0CFE2')
im.save(O/'P21_v14_趾尖长弧同机位对照.jpg',quality=94,optimize=True)
lic=json.loads((I/'LICENSE_REGISTRY.json').read_text());lic['scope']+=' P2.1 v14 source-derived eight small toe silhouette revisions; four second/third toe cap meshes authored in local scripts; no outside art or paid tools.';(O/'LICENSE_REGISTRY.json').write_text(json.dumps(lic,indent=2,ensure_ascii=False))
(O/'P21_v14_趾尖长弧修订.md').write_text("""# Human Studio · v14 趾尖长弧

v13 倒角较小。这次对双脚第二、第三趾的前端重新铺面，保留真正的连接环，再把两侧方角拉成长弧，趾尖的纵向最前点沿用 v13。第四、第五趾做更小的轮廓微调，大拇趾、趾根、脚掌和人物其他部位保留。八片独立甲面保留平面大小和外轮廓，随新趾尖重新贴合。

用同一正交坐标投影轮廓叠线，排除光照和材质的影响。保持分趾，双脚八条趾缝均有实测透空，静态整体没有检出非邻接面穿插。局部新图岛放在 UDIM 1011，其他 UV 角沿用之前的坐标，精确三角面积测试未发现重叠。内部静态审片资产，未冻结拓扑，未做骨骼、动画或商业放行。

复现：从已交付 v13 ZIP 中取整合 Blender 文件和 v13_final_state.npz。脚本顺序 arcwarp.py、arcwarp_check.py，随后 loft.py bold、Blender 后台 deploy.py -- bold、render.py -- V13 / bold、check.py -- bold、outline.py bold、package.py。UV 检测依赖 v09 包中 uvcheck.cpp 和 uvcore.py。保留旧版本不覆盖。
""")
archive=O/'Human_Studio_P21_v14_Toe_Long_Arcs_INTERNAL.zip'
needed=['Female_Integrated_Canonical_v14_Long_Arc_bold_INTERNAL.blend','Nail_Anchors_v14_bold.json','Neck_Interface_v14_bold.json','Toe_Arc_Static_QA_v14_bold.json','Toe_Outline_Comparison_v14.json','LICENSE_REGISTRY.json','P21_v14_趾尖长弧修订.md','P21_v14_趾尖长弧同机位对照.jpg','P21_v14_双脚趾尖轮廓叠线.jpg']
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
