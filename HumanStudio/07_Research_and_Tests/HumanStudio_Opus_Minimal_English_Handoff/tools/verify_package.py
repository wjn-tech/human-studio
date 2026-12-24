"""Verify English-only text/names and inspect typed content. Does not OCR example images."""
from pathlib import Path
import re,json,zipfile,numpy as np,struct
root=Path(__file__).resolve().parents[1]
cjk=re.compile(r'[\u2e80-\u2fff Zenium-What’s wrong with you?-Zenium\U00020000-\U0002fa1f]')
def check(s,p):
 if cjk.search(str(s)):raise ValueError(f'CJK text found: {p}')
def walk(x,p):
 if isinstance(x,dict):
  for k,v in x.items():check(k,p);walk(v,p)
 elif isinstance(x,list):
  for v in x:walk(v,p)
 elif isinstance(x,str):check(x,p)
for p in root.rglob('*'):
 if not p.is_file():continue
 check(p.relative_to(root),p)
 if p.suffix.lower() in ['.json','.md','.txt','.py','.obj']:
  t=p.read_text('utf-8');check(t,p)
  if p.suffix=='.json':walk(json.loads(t),p)
 elif p.suffix=='.npz':
  with np.load(p,allow_pickle=False) as d:
   for k in d.files:
    check(k,p)
    x=d[k]
    if x.dtype.kind in 'US':check(' '.join(map(str,x.ravel())),p)
 elif p.suffix=='.glb':
  b=p.read_bytes();n=struct.unpack_from('<I',b,12)[0];walk(json.loads(b[20:20+n]),p)
print('English-only filenames and text; structured data checked; image and Blender review separate.')
