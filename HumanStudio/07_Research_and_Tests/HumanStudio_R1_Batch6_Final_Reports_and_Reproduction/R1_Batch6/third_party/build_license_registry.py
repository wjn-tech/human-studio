#!/usr/bin/env python3
"""B6 release license registry from actual prior manifests and exact selected code."""
from pathlib import Path
import hashlib,json,argparse,subprocess
p=argparse.ArgumentParser()
p.add_argument('--root',type=Path,default=Path('B6_baseline'))
p.add_argument('--output',type=Path,default=Path(__file__).resolve().parent/'LICENSE_REGISTRY.json')
p.add_argument('--test-lock',type=Path,default=Path('B6_reference/R1_Batch5/tests/browser_tools/package-lock.json'))
a=p.parse_args();r=a.root.resolve();sha=lambda b:hashlib.sha256(b).hexdigest()
def read(rel):return (r/rel).read_bytes()
def data(rel):return json.loads(read(rel))
sourcepath='R1_input/HumanStudio_R1/assets/bundle/manifest.json'
source=data(sourcepath)
assert len(source['assets'])==45
assert all(x['license']['distributionPolicy']=='internal-only' for x in source['assets'])
r0=data('R1_input/HumanStudio_R1/research/R0/Humanoit_Public_Source_Manifest.json')
assert r0['commit']=='7c9c8984a696cb7cc65d9bc0a5bf421b79cc6da4'
orig={x['path']:x for x in r0['files']}
b4=data('R1_Batch4/third_party/Third_Party_Dependency_Registry.json')
upstream=[]
def add(original,local,notice,scope):
 b=read(local);f=orig[original];assert len(b)==f['bytes'] and sha(b)==f['sha256'],local
 assert sha(read(notice))==orig['LICENSE']['sha256']
 upstream.append({'originalPath':original,'localPath':local,'sha256':sha(b),'bytes':len(b),'source':'https://github.com/azakhary/humanoit/blob/'+r0['commit']+'/'+original,'license':'MIT','classification':'A (selected original code only)','licenseNotice':notice,'scope':scope,'commercialUseCode':True,'modifyCode':True,'distributeCode':True,'conditions':'preserve entire copyright and MIT license notice; does not grant rights to art/data/models'})
add('src/character/morph.js','R1_Batch3/reference/upstream_humanoit/morph.js','R1_Batch3/reference/upstream_humanoit/LICENSE','optional sparse Float32 comparison/preview helper; not the native deformation engine')
for x in b4['original_files']:
 if x['upstream_path']=='LICENSE':continue
 add(x['upstream_path'],'R1_Batch4/'+x['path'],'R1_Batch4/'+x['license_file'],x['scope'])
# Derived export function bodies independently rechecked against original.
bake=read('R1_Batch4/adapters/humanoit/export/upstream/bake.js');extract=read('R1_Batch4/adapters/humanoit/export/upstream/export-geometry.mjs')
i=bake.index(b'export function expandAttribute(');j=bake.index(b'// Grow each chart',i);piece=bake[i:j]
assert piece.rstrip() in extract
derive={'path':'R1_Batch4/adapters/humanoit/export/upstream/export-geometry.mjs','sha256':sha(extract),'source':'src/studio/bake.js','exactSourceFunctionSliceSHA256':sha(piece),'excludes':'fabricGLSL and private material bake closure','license':'MIT','notice':'R1_Batch4/adapters/humanoit/export/upstream/LICENSE','commercialUseCode':True,'modifyCode':True,'distributeCode':True,'conditions':'preserve complete copyright and MIT permission notices'}
threebase='R1_Batch4/node_modules/three/'
pkg=data(threebase+'package.json');assert pkg['version']=='0.181.2' and pkg['license']=='MIT'
lock=data('R1_Batch4/package-lock.json')['packages']['node_modules/three']
assert lock['version']=='0.181.2' and lock['integrity']=='sha512-k/CjiZ80bYss6Qs7/ex1TBlPD11whT9oKfT8oTGiHa34W4JRd1NiH/Tr1DbHWQ2/vMUypxksLnF2CfmlmM5XFQ=='
threefiles=['build/three.module.js','build/three.core.js','examples/jsm/exporters/GLTFExporter.js','examples/jsm/controls/OrbitControls.js','LICENSE','package.json']
three=[];assert (r/threebase).exists()
for rel in threefiles:
 b=read(threebase+rel);three.append({'path':threebase+rel,'sha256':sha(b),'bytes':len(b)})
actual_three={f.relative_to(r/threebase).as_posix() for f in (r/threebase).rglob('*') if f.is_file()}
assert actual_three==set(threefiles),(actual_three-set(threefiles))
testlock=json.loads(a.test_lock.read_text())
test_deps=[{'path':k,'version':x['version'],'license':x['license'],'integrity':x['integrity'],'scope':'QA only / excluded from portable release','conditions':'if distributed, comply with applicable source, notice and bundled native component terms'} for k,x in testlock['packages'].items() if k]
asset_records=[{'id':x['id'],'type':x['type'],'version':x['version'],'status':x['status'],'source':x['license']['source'],'licenseStatus':x['license']['status'],'distributionPolicy':x['license']['distributionPolicy'],'payloadCount':len(x['files']),'payloadHashes':{f['path']:f['sha256'] for f in x['files']},'commercialUse':None,'publicRedistribution':False,'sourceRightsVerified':False} for x in source['assets']]
result={
 'schemaVersion':'1.0.0','release':'Human Studio R1 Batch6 internal-only optimization and acceptance audit',
 'scope':'No art regeneration, no topology/UV change, no new Morph/rig/animation/cloth/hair development or training; own glue optimization only. Code rights are distinct from model/art rights.',
 'sourceAssetManifest':{'path':sourcepath,'sha256':sha(read(sourcepath)),'assets':45,'declaredPayloads':len({f['path'] for x in source['assets'] for f in x['files']})},
 'sourceAssetProvenance':[
 {'asset':'body.canonical.v14 + derived body fields, textures, material, nails and legacy assets','originalReference':'20261221004810_3d2db7ae.glb (prior user-provided AI source, reported identifier; actual raw GLB not re-retrieved here)','currentSource':'P2.3M Core INTERNAL and verified R1 canonical extraction','provider':None,'modelVersion':None,'generationTerms':None,'commercialUse':None,'sourceLicenseAndReferenceRights':'unresolved, not presumed','modificationAndDistribution':'existing authorized internal project work only; no public redistribution or production release','action':'confirm AI generation provider/model/terms, inputs/reference rights, copyright and downstream commercial distribution before clearance'},
 {'asset':'head.canonical.v2 + V2-specific archived source texture/material and review parts','originalReference':'20261222130955_b8f52e94.glb','libraryFileId':'libfile_fde3_f-8cb0884a382c8191b1e27e010b78ace9_e0bdaaea1c6c819181fa1d31399cc7a1','libraryReferenceEvidence':'user-provided project provenance identifier; this audit did not re-download or assert a byte hash of original GLB','currentSource':'Female_Head_Canonical_V2_UV_Refined.blend (V10 candidate, as embedded frozen R1 manifest)','provider':None,'modelVersion':None,'generationTerms':None,'commercialUse':None,'sourceLicenseAndReferenceRights':'separate unresolved V2 source generation/license and reference rights; not inherited from old head or body','modificationAndDistribution':'authorized internal development only; no production or public distribution permission inferred','action':'independently obtain generation source/provider/model version applicable terms, input/references permission, AI output rights, commercial distribution terms and any attribution; retain distinct provenance'}
 ],
 'allAssetRecordsInternalOnly':asset_records,
 'selectedHumanoit':{'commit':r0['commit'],'upstreamOriginalFiles':upstream,'derivedExport':derive,'sourceScopeOnly':True,'privateAssetPayloadsIncluded':False,'otherMaterialCodeNotIncluded':'fabric.js excluded; bake.js source kept for provenance only'},
 'three':{'name':'three','version':pkg['version'],'license':'MIT','lockIntegrity':lock['integrity'],'source':lock['resolved'],'files':three,'commercialUseCode':True,'modifyCode':True,'distributeCode':True,'notice':threebase+'LICENSE','condition':'preserve full license; exact six minimal files only; no unrelated codecs or examples'},
 'testTools':{'npm':test_deps,'node':{'scope':'user installed prerequisite / test runtime; not bundled','versionTested':subprocess.check_output(['node','--version'],text=True).strip()},'blender':{'scope':'external QA only; not bundled','versionTested':'4.3.2','license':'GPL-3.0-or-later (Blender executable)'},'pythonAndNumPy':{'scope':'external QA and immutable archived source; interpreter/wheels not bundled','licenses':'PSF; NumPy BSD-3-Clause, respectively'},'chromiumNativeBinary':'Browser toolchain has its own notices and licensing; no binary shipped; does not grant Humanoit or art rights'},
 'prohibitedAssetsExclusions':['private CharacterRuntime student weights/calibration/model','PrivateAssets/Materials and Library upstream data','legacy Epic MetaHuman DNA, morph, rig, pose and textures','SAFE-Hair noncommercial weights/data; USC-HairSalon research assets','NeDO unresolved model checkpoint/native solver distribution','unapproved upstream garment/hair/stock head/artwork; no whole framework import','unmanifested local __pycache__ artifacts excluded'],
 'productionGate':'Do not publicly host, distribute or commercially release this editor package or assets. Loopback-only static service, no network import. Commercial use clearance is not asserted by this audit.',
 'unresolvedTechnicalGates':['V2 candidate head not frozen; neck cross section mismatch, eye and mouth structures not integrated','head material and identity UV adaptation not accepted; source textures archived, no old face maps assigned','production rig, facial Morph, animation, cloth, hair and physical simulation deferred']
}
a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'status':'PASS','assetRecords':45,'assetPayloads':result['sourceAssetManifest']['declaredPayloads'],'humanoitOriginalCodeFiles':len(upstream),'derivedExport':1,'threeFiles':len(three),'testOnlyNpm':len(test_deps),'productionCleared':False},indent=2))
