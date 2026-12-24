"""Publish confidence-gated data normals alongside independently archived raw bake."""
from pathlib import Path
import hashlib,json,struct,subprocess
import numpy as np
from PIL import Image

R=Path(__file__).resolve().parent
W=R/'_work_sequential_NORMAL_2048'
outmeta={}
rawdir=R/'raw_normal';rawdir.mkdir(exist_ok=True)
def dimensions(p):
 with p.open('rb') as f:
  a=f.read(33)
 assert a[:8]==b'\x89PNG\r\n\x1a\n' and a[12:16]==b'IHDR'
 return struct.unpack('>IIBB',a[16:26])
def smooth(v,a,b):
 t=np.clip((v-a)/(b-a),0.,1.);return t*t*(3-2*t)
for u in range(1001,1012):
 name=f'Body_TangentNormal_OpenGL.{u}.png';p=W/name
 if not p.exists():continue
 # Avoid reading partially-written files during the separate sequential process.
 try:
  with Image.open(p) as img:img.verify()
 except (OSError,SyntaxError):
  continue
 w,h,d,t=dimensions(p)
 assert (w,h,d,t)==(2048,2048,16,2),(p,w,h,d,t)
 img=np.frombuffer(subprocess.check_output(['convert',str(p),'-endian','LSB','-depth','16','rgb:-']),dtype='<u2').reshape(h,w,3)
 v=img.astype(np.float32)/32767.5-1
 norm=np.linalg.norm(v,axis=2)
 rawmask=np.asarray(Image.open(R/f'Body_BakeConfidence.{u}.png').resize((w,h),Image.Resampling.BILINEAR),dtype=np.float32)/255.
 reliable=(rawmask>.10)
 gate=rawmask*smooth(v[:,:,2],.15,.67)*(1-smooth(abs(norm-1),.025,.15))
 if u>=1009:gate[:]=0.
 # The seam silences unusable bake pixels before runtime NormalMap, not the skinned geometry.
 v*=gate[:,:,None]
 v[:,:,2]+=1-gate
 v/=np.maximum(np.linalg.norm(v,axis=2,keepdims=True),1e-6)
 write=np.rint((v+1)*32767.5).clip(0,65535).astype('<u2')
 out=R/name
 subprocess.run(['convert','-size',f'{w}x{h}','-depth','16','-endian','LSB','rgb:-','-strip',
  '-define','png:color-type=2','-define','png:bit-depth=16',str(out)],input=write.tobytes(),check=True)
 assert dimensions(out)==(w,h,d,t)
 target=rawdir/(f'Body_TangentNormal_Raw_Cycles.{u}.png');target.write_bytes(p.read_bytes())
 outmeta[str(u)]={'raw_sha256':hashlib.sha256(target.read_bytes()).hexdigest(),
  'viewport_sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'angular_gate_texels':int(np.count_nonzero(gate>0)),
  'raw_below_z_half_among_geometric_confidence':int(np.count_nonzero((img[:,:,2]<32768)&reliable)),
  'source_foot_tile_gated_off':u>=1009,'bytes_viewport':out.stat().st_size,'bytes_raw':target.stat().st_size}
 print(u,outmeta[str(u)],flush=True)
(R/'_Normal_QA.json').write_text(json.dumps(outmeta,indent=2))
