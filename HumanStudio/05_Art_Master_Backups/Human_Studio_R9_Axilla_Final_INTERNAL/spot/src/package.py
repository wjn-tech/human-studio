from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import json,hashlib,numpy as np
from PIL import Image,ImageDraw,ImageFont
P=Path('spot');W=P/'work';O=P/'out';R=O/'Views';r=O/'Bump_Report.json'
j=json.loads(r.read_text());assert j['reopened']['outside_bump_vertex_positions_identical']
D=np.load(W/'patches.npz');V=np.load(W/'input.npz')['V'];rim=V[D['left_bump_rim']]
span=(rim.max(0)-rim.min(0))*1000
j['localized_patch_dimensions_yz_mm']=[round(float(a),2) for a in span[1:]];r.write_text(json.dumps(j,indent=2))
font=lambda s,b=False:ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if b else 'Regular')+'.ttc',s,index=2)
a=Image.new('RGB',(1140,690),'#222936');d=ImageDraw.Draw(a)
d.text((22,10),'Human Studio  /  R9 左腋下方收尾',font=font(29,True),fill='#ecf0f7')
d.text((22,55),'同机位灰模  ·  只修标记内的小凸点',font=font(18),fill='#bfcddb')
for i,code in enumerate(['R8','R9']):
 x=20+560*i
 dv=Image.open(R/f'{code}_Detail.png').crop((155,200,749,815)).resize((404,418),Image.Resampling.LANCZOS)
 a.paste(dv,(x,120))
 if i==0:
  d.ellipse((x+121,120+151,x+285,120+340),outline='#d6a671',width=2)
 q=Image.open(R/f'{code}_Context.png').crop((86,171,484,715)).resize((141,193),Image.Resampling.LANCZOS)
 a.paste(q,(x+414,120))
 d.text((x,83),code+(' 修前' if i==0 else ' 修后'),font=font(21,True),fill='#f2f2f4')
 t=Image.open(R/f'{code}_Side.png').crop((150,350,793,650)).resize((310,144),Image.Resampling.LANCZOS)
 a.paste(t,(x,542))
 d.text((x+322,560),'正侧面',font=font(17),fill='#bfcddb')
a.save(O/'R9_左侧凸点修前修后.jpg',quality=94)
p=json.loads(Path('axilla/out/LICENSE_REGISTRY.json').read_text());p['scope']+=' R9 isolated local bump repair; no new source.'
p['entries'].append(dict(id='artifact.r9_left_bump',name='R9 left axilla micro-patch',version='R9',kind='derived_art',source='R8 body',original_license='Inherited AI source rights pending',decision='internal_only_block_release',commercial_use='unverified',modification='internal_prototype_only',in_game_asset_redistribution=False,other_restrictions='Internal art review; commercial rights not inferred.'))
(O/'LICENSE_REGISTRY.json').write_text(json.dumps(p,ensure_ascii=False,indent=2))
(O/'R9_审片与复现.md').write_text(f"""# Human Studio R9
只重建 R8 左腋下方的小凸点，修补范围在侧面投影约 {span[1]:.1f} × {span[2]:.1f} mm。沿原边焊接，不用材质遮挡，不修改自然腋窝折线、其他衣痕或身体比例。补片外保留 {j['old_vertices_bit_identical']:,} 个旧顶点坐标及原面的绕序；检查未发现由补片新增的非邻接相交候选。仍是内部审片资产。
复现：将 R8 原工程放在 `axilla/out/Female_Integrated_Axilla_Study.blend`。恢复原目录结构后依次运行 `blender -b -P spot/src/views.py -- R8`（提取输入）、`blender -b -P spot/src/install.py`（使用包中验证过的局部补片）、`blender -b -P spot/src/verify.py` 和 `blender -b -P spot/src/views.py -- R9`。用 `spot/src/reconstruct.py` 重新生成补片可选。
""")
f=O/'Human_Studio_R9_Axilla_Final_INTERNAL.zip'
with ZipFile(f,'w',ZIP_DEFLATED,compresslevel=5) as z:
 for k in [*O.glob('*.blend'),*O.glob('*.json'),*O.glob('*.md'),*O.glob('*.jpg'),*R.glob('*.png'),*P.joinpath('src').glob('*.py'),W/'patches.npz',W/'patch_rejected.json']:z.write(k,k.as_posix())
with ZipFile(f) as z:assert not z.testzip();assert hashlib.sha256(z.read(str(O/'Female_Integrated_Axilla_Final.blend'))).hexdigest()==j['output_sha256'];print(f.stat().st_size)
