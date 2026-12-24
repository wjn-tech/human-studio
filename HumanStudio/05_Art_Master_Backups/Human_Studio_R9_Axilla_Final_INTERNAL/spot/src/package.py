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
d.text((22,10),'Human Studio  /  R9 Down below the left armpit.',font=font(29,True),fill='#ecf0f7')
d.text((22,55),'Co-location gray model  ·  Only the small spots in the mark are fixed',font=font(18),fill='#bfcddb')
for i,code in enumerate(['R8','R9']):
 x=20+560*i
 dv=Image.open(R/f'{code}_Detail.png').crop((155,200,749,815)).resize((404,418),Image.Resampling.LANCZOS)
 a.paste(dv,(x,120))
 if i==0:
  d.ellipse((x+121,120+151,x+285,120+340),outline='#d6a671',width=2)
 q=Image.open(R/f'{code}_Context.png').crop((86,171,484,715)).resize((141,193),Image.Resampling.LANCZOS)
 a.paste(q,(x+414,120))
 d.text((x,83),code+(' Before the repairs' if i==0 else ' Fix it.'),font=font(21,True),fill='#f2f2f4')
 t=Image.open(R/f'{code}_Side.png').crop((150,350,793,650)).resize((310,144),Image.Resampling.LANCZOS)
 a.paste(t,(x,542))
 d.text((x+322,560),'Front side',font=font(17),fill='#bfcddb')
a.save(O/'R9_Left_Protrusion_Before_After.jpg',quality=94)
p=json.loads(Path('axilla/out/LICENSE_REGISTRY.json').read_text());p['scope']+=' R9 isolated local bump repair; no new source.'
p['entries'].append(dict(id='artifact.r9_left_bump',name='R9 left axilla micro-patch',version='R9',kind='derived_art',source='R8 body',original_license='Inherited AI source rights pending',decision='internal_only_block_release',commercial_use='unverified',modification='internal_prototype_only',in_game_asset_redistribution=False,other_restrictions='Internal art review; commercial rights not inferred.'))
(O/'LICENSE_REGISTRY.json').write_text(json.dumps(p,ensure_ascii=False,indent=2))
(O/'R9_Review_and_Reproduction.md').write_text(f"""# Human Studio R9
Rebuild Only R8 The small bump below the left armpit, the patching range is projected on the side. {span[1]:.1f} × {span[2]:.1f} mm。Welding along the original margin without material cover, without modifying the natural armpit folding line, other clothing marks or body ratio. {j['old_vertices_bit_identical']:,} The coordinates of the old toppoint and the original intruding; no non-neighborship candidates added to the supplement were identified. The internal documentation assets remain。
Revert: to R8 The original project is in `axilla/out/Female_Integrated_Axilla_Study.blend`。Run in turn after restoring the original directory structure `blender -b -P spot/src/views.py -- R8`（Ripping Inputs）、`blender -b -P spot/src/install.py`（Use a local patch verified in the package）、`blender -b -P spot/src/verify.py` and `blender -b -P spot/src/views.py -- R9`。Use `spot/src/reconstruct.py` Regeneration of supplements optional。
""")
f=O/'Human_Studio_R9_Axilla_Final_INTERNAL.zip'
with ZipFile(f,'w',ZIP_DEFLATED,compresslevel=5) as z:
 for k in [*O.glob('*.blend'),*O.glob('*.json'),*O.glob('*.md'),*O.glob('*.jpg'),*R.glob('*.png'),*P.joinpath('src').glob('*.py'),W/'patches.npz',W/'patch_rejected.json']:z.write(k,k.as_posix())
with ZipFile(f) as z:assert not z.testzip();assert hashlib.sha256(z.read(str(O/'Female_Integrated_Axilla_Final.blend'))).hexdigest()==j['output_sha256'];print(f.stat().st_size)
