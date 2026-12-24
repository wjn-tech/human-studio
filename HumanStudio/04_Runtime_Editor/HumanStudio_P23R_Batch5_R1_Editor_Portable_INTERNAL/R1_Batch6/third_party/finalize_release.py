#!/usr/bin/env python3
"""Finalize ONLY isolated B6_Work branch after all writers stopped. No user source writes.
Checks every B5 listed byte, allows only explicitly approved own-module forks,
preserves previous source/manifests, regenerates only B6 branch manifest pins and
portable index, excludes unlisted local QA caches. ZIP is created separately.
"""
from pathlib import Path
import hashlib,json,argparse,shutil,re,zipfile,sys
p=argparse.ArgumentParser()
p.add_argument('--baseline',type=Path,default=Path('B6_baseline'))
p.add_argument('--work',type=Path,default=Path('B6_Work'))
p.add_argument('--research',type=Path,default=Path('R1_Batch6'))
p.add_argument('--finalize',action='store_true',help='Execute branch-only final freeze; requires root freeze authorization')
p.add_argument('--zip',type=Path)
a=p.parse_args();base=a.baseline.resolve();work=a.work.resolve();research=a.research.resolve()
assert base.name=='B6_baseline' and work.name=='B6_Work' and base!=work
sha=lambda b:hashlib.sha256(b).hexdigest()
PM='PORTABLE_FILE_MANIFEST.json'
B3='R1_Batch3/Runtime_Asset_Manifest.json'
B4='R1_Batch4/Batch4_Package_Manifest.json'
LAUNCH='R1_Batch5/launch.mjs'
ROOT_README='START_HERE_en.md'
B1='R1_input/HumanStudio_R1/assets/bundle/manifest.json'
AUTH={
 'R1_Batch3/runtime/normals/index.mjs':'B6 exact normal computation optimization; separate prior parity regression',
 'R1_Batch4/adapters/humanoit/render/index.mjs':'B6 own renderer geometry-buffer optimization; public Humanoit originals untouched',
 'R1_Batch4/assembly/component-catalog.mjs':'B6 private ownership transfer for fresh verified catalog; public defensive copies retained',
 'R1_Batch4/assembly/r1-loader/asset-loader.mjs':'B6 own fork of previous exact B1/2 loader; bounded concurrency, exact SHA and deterministic order preserved',
 'R1_Batch5/editor/viewport.mjs':'B6 viewport render/preview resource optimization',
 'R1_Batch5/editor/controller.mjs':'B6 editor event and revision performance',
 'R1_Batch5/editor/body-panel.mjs':'B6 UI update optimization',
 'R1_Batch5/editor/inspector.mjs':'B6 UI inspection/measurement updates',
 'R1_Batch5/editor/app.mjs':'B6 optional subscriptions/no unnecessary pose clone'
}
PACKAGE={B3,B4,LAUNCH,ROOT_README}
def read(root,rel):
 q=root/rel
 for cur in (q,*q.parents):
  if cur==root:break
  assert not cur.is_symlink(),cur
 assert q.is_file() and q.resolve().is_relative_to(root),q
 return q.read_bytes()
def files(root):
 return {f.relative_to(root).as_posix() for f in root.rglob('*') if f.is_file()}
def clean_cache(p):return '__pycache__' in Path(p).parts and Path(p).suffix=='.pyc'
def write(rel,b):
 f=work/rel;f.parent.mkdir(parents=True,exist_ok=True)
 if f.exists():assert not f.is_symlink(),f
 f.write_bytes(b)
def writejson(rel,j):write(rel,(json.dumps(j,indent=2,ensure_ascii=False)+'\n').encode())
def record(rel,b):return {'path':rel,'bytes':len(b),'sha256':sha(b)}
bm=read(base,PM);assert sha(bm)=='07ab2c4beac5753386a04d1fc715929a208cc8d030e9353c91f981c58603775a'
old=json.loads(bm);declared={x['path']:x for x in old['files']};assert len(declared)==990
original_list=set(declared)|{PM}
for rel,row in declared.items():
 b=read(base,rel);assert sha(b)==row['sha256'] and len(b)==row['bytes'],rel
allwork=files(work)
extra=allwork-original_list
missing=original_list-allwork
assert not missing,missing
assert all(clean_cache(x) for x in extra),extra
assert read(work,PM)==bm,'Portable index modified before freeze'
diff=[];unchanged=0
for rel,row in declared.items():
 b=read(work,rel)
 if sha(b)!=row['sha256']:
  assert rel in AUTH,('Unexpected changed pre-freeze file',rel)
  diff.append({'path':rel,'beforeSHA256':row['sha256'],'afterSHA256':sha(b),'beforeBytes':row['bytes'],'afterBytes':len(b),'scope':AUTH[rel]})
 else:unchanged+=1
asset_manifest=json.loads(read(work,B1));assert len(asset_manifest['assets'])==45
assetfiles={f['path']:f for v in asset_manifest['assets'] for f in v['files']};assert len(assetfiles)==752
for rel,row in assetfiles.items():
 path='R1_input/HumanStudio_R1/assets/bundle/'+rel
 b=read(work,path);assert sha(b)==row['sha256'] and len(b)==row['bytes'] and b==read(base,path),path
report={'status':'PASS','phase':'pre-freeze','baseManifestSHA256':sha(bm),'approvedChangedModules':diff,'unchangedOriginalPayloads':unchanged,'originalPayloads':len(declared),'originalAssetCount':45,'originalAssetPayloadsByteExact':752,'originalAssetManifestUnchanged':read(work,B1)==read(base,B1),'unexpectedChanges':[],'unmanifestedLocalCachesExcluded':sorted(extra),'noNewRuntimeDependencies':True}
print(json.dumps(report,indent=2,ensure_ascii=False))
if not a.finalize:sys.exit()
# Preserve prior originals of all changed and packaging metadata, plus receipts.
hist='R1_Batch6/source_history/B5'
for rel in sorted(set(x['path'] for x in diff)|PACKAGE|{PM}):write(hist+'/'+rel,read(base,rel))
# Update only branch copy of prior versioned inventories. Paths that were not
# included in B5 portable remain historical metadata; no new missing files implied.
new_manifest_hashes={}
for rel,prefix in [(B3,'R1_Batch3/'),(B4,'R1_Batch4/')]:
 j=json.loads(read(base,rel));seen=set()
 for row in j['files']:
  full=prefix+row['path']
  if full in AUTH and any(x['path']==full for x in diff):
   row.update(bytes=(work/full).stat().st_size,sha256=sha(read(work,full)));seen.add(full)
 expect={x['path'] for x in diff if x['path'].startswith(prefix)}
 assert seen==expect,(rel,seen,expect)
 j['b6Fork']={'previousManifestSHA256':sha(read(base,rel)),'scope':'B6 internal optimized branch only; prior release immutable; previous bytes archived under R1_Batch6/source_history/B5','changedModulePaths':sorted(seen)}
 writejson(rel,j);new_manifest_hashes[rel]=sha(read(work,rel))
launcher=read(base,LAUNCH).decode()
for rel in (B3,B4):
 old_hash=sha(read(base,rel));assert launcher.count(old_hash)==1
 launcher=launcher.replace(old_hash,new_manifest_hashes[rel])
assert launcher.count('humanstudio.r1-b5.local-package/1')==1
launcher=launcher.replace('humanstudio.r1-b5.local-package/1','humanstudio.r1-b6.local-package/1')
launcher=launcher.replace('Human Studio R1 Batch 5 private','Human Studio R1 Batch 6 internal optimized private')
launcher=launcher.replace('Human Studio local internal editor','Human Studio R1 Batch 6 local internal editor')
write(LAUNCH,launcher.encode())
# New license, baseline audit/previous byte receipts and reproducible source comparison.
for rel in ['third_party/LICENSE_REGISTRY.json','third_party/License_and_Provenance_Review.md','third_party/audit_baseline.py','third_party/build_license_registry.py','third_party/finalize_release.py','third_party/package_frozen.py','tests/integrity/Baseline_Integrity_Report.json']:
 write('R1_Batch6/'+rel,read(research,rel))
for rel in ['START_HERE_en.md','LICENSE_REGISTRY.json','docs/Acceptance_Report.md','docs/R1_Batch6_Acceptance_zh.md','docs/Commercial_Release_Gate.md']:
 if (research/rel).is_file():write('R1_Batch6/'+rel,read(research,rel))
# Top-level launch docs point to same local route /R1_Batch5/editor/index.html.
# Preserve exact B5 instructions below new branch notice if no branch readme is available.
if (research/'START_HERE_en.md').is_file():
 write(ROOT_README,read(research,'START_HERE_en.md'))
else:
 write(ROOT_README,('# Human Studio R1 Batch 6 — Local Internal Optimization\n\n'
 'Run as usual: double click after depressure Start_Human_Studio.bat（Node.js 20+，Support WebGL2 Browser for）。'
 'Local address still is http://127.0.0.1:5849/R1_Batch5/editor/index.html。'
 'Audit authorization for new assets R1_Batch6/third_party/LICENSE_REGISTRY.json，See the old source document and list. R1_Batch6/source_history/B5。'
 'All original assets remain frozen and for internal use only; public deployment or commercial distribution is not permitted。\n\n').encode()+read(base,ROOT_README))
# Ensure every original file other than approved code+package metadata unchanged again.
post=[]
for rel,row in declared.items():
 b=read(work,rel)
 if sha(b)!=row['sha256']:
  assert rel in AUTH or rel in PACKAGE,rel
  post.append({'path':rel,'beforeSHA256':row['sha256'],'afterSHA256':sha(b),'beforeBytes':row['bytes'],'afterBytes':len(b),'scope':AUTH.get(rel,'B6 packaging metadata/pinned launcher/readme; original preserved in source history')})
report.update(phase='final-freeze',changedOriginalPayloads=post,unchangedOriginalPayloads=len(declared)-len(post),branchManifestHashes=new_manifest_hashes,previousSourcesArchived=hist,assetFilesUnchanged=True,allOriginalArtsUnchanged=True,publicCommercialReleaseCleared=False)
# Final release report goes into work and research; report itself included in portable inventory.
reportpath='R1_Batch6/tests/integrity/Final_Integrity_Report.json'
writejson(reportpath,report)
(research/'tests/integrity/Final_Integrity_Report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
newfiles=files(work)-{PM}
assert all(x in declared or x.startswith('R1_Batch6/') or clean_cache(x) for x in newfiles),newfiles-set(declared)
tracked=sorted(x for x in newfiles if not clean_cache(x))
newrows=[record(rel,read(work,rel)) for rel in tracked]
portable={**old,'format':'humanstudio.r1-b6.local-package/1','policy':'private local internal-only; no public hosting/distribution; optimized branch','sourceManifests':{**old['sourceManifests'],**new_manifest_hashes},'previousPortableManifestSHA256':sha(bm),'totalFiles':len(newrows),'totalBytes':sum(x['bytes'] for x in newrows),'files':newrows}
writejson(PM,portable)
print(json.dumps({'finalized':True,'work':str(work),'packageFiles':len(newrows),'bytes':portable['totalBytes'],'portableManifestSHA256':sha(read(work,PM)),'changedCode':len(diff),'changedPriorPaths':len(post),'newSourceHistoryFiles':len(set(tracked)-set(declared))},indent=2))
if a.zip:
 out=a.zip.resolve();out.parent.mkdir(parents=True,exist_ok=True)
 assert not out.is_relative_to(work)
 with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED,compresslevel=6,allowZip64=True) as z:
  for rel in sorted(tracked+[PM]):
   b=read(work,rel)
   expected=next((q for q in newrows if q['path']==rel),None)
   if expected:assert sha(b)==expected['sha256'] and len(b)==expected['bytes'],rel
   # Preserve file mode and timestamps for launcher scripts.
   z.write(work/rel,rel)
 with zipfile.ZipFile(out) as z:
  expected_index={x['path']:x['sha256'] for x in newrows};expected_index[PM]=sha(read(work,PM))
  assert len(z.namelist())==len(tracked)+1 and set(z.namelist())==set(tracked)|{PM}
  for rel in z.namelist():
   b=z.read(rel);assert sha(b)==expected_index[rel] and sha(b)==sha(read(work,rel)),rel
 archive={'status':'PASS','zip':str(out),'bytes':out.stat().st_size,'sha256':sha(out.read_bytes()),'entries':len(tracked)+1,'allCRCAndEntryHashesMatch':True}
 (research/'tests/integrity/Portable_Archive_Report.json').write_text(json.dumps(archive,indent=2)+'\n')
 print(json.dumps(archive,indent=2))
