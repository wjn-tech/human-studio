#!/usr/bin/env python3
"""Pack a finalized B6_Work release, independently compare manifest and every ZIP entry."""
from pathlib import Path
import json,hashlib,zipfile,argparse
p=argparse.ArgumentParser()
p.add_argument('--work',type=Path,default=Path('B6_Work'))
p.add_argument('--output',type=Path,required=True)
p.add_argument('--report',type=Path,default=Path('R1_Batch6/tests/integrity/Portable_Archive_Report.json'))
a=p.parse_args();r=a.work.resolve();assert r.name=='B6_Work'
sha=lambda b:hashlib.sha256(b).hexdigest()
def safe(path):
 f=r/path
 assert f.is_file() and f.resolve().is_relative_to(r)
 for p in (f,*f.parents):
  if p==r:break
  assert not p.is_symlink(),p
 return f
mdata=safe('PORTABLE_FILE_MANIFEST.json').read_bytes();m=json.loads(mdata)
assert m['format']=='humanstudio.r1-b6.local-package/1' and m['sourceAssets']==45 and m['sourceFiles']==752
expected={x['path']:(x['sha256'],x['bytes']) for x in m['files']}
assert len(expected)==m['totalFiles']
expected['PORTABLE_FILE_MANIFEST.json']=(sha(mdata),len(mdata))
allfiles={p.relative_to(r).as_posix() for p in r.rglob('*') if p.is_file()};extra=allfiles-set(expected)
assert not (set(expected)-allfiles)
assert all('__pycache__' in Path(x).parts and Path(x).suffix=='.pyc' for x in extra),extra
out=a.output.resolve();assert not out.is_relative_to(r);out.parent.mkdir(parents=True,exist_ok=True)
with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED,compresslevel=6,allowZip64=True) as z:
 for rel,(h,n) in sorted(expected.items()):
  p=safe(rel);b=p.read_bytes();assert sha(b)==h and len(b)==n,rel
  z.write(p,rel)
with zipfile.ZipFile(out) as z:
 assert set(z.namelist())==set(expected) and len(z.namelist())==len(expected)
 for rel in z.namelist():
  b=z.read(rel);h,n=expected[rel];assert sha(b)==h and len(b)==n,rel
report={'status':'PASS','zip':str(out),'bytes':out.stat().st_size,'sha256':sha(out.read_bytes()),'entries':len(expected),'assetCount':45,'assetPayloadCount':752,'allArchiveHashesAndCRCMatchPortableManifest':True,'excludedLocalQACaches':sorted(extra)}
a.report.write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
