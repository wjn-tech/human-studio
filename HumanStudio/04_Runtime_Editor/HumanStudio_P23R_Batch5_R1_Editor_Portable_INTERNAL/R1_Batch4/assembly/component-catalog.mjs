// Human Studio R1 Batch4: verified independent-component catalog and conservative preview slot policy.
// This module wraps the exact original Batch1/2 byte-verifying loader. It performs no geometry fitting.
import {loadBundle,loadBrowserBundle,validateManifest} from './r1-loader/asset-loader.mjs';
export const ASSEMBLY_VERSION='1.0.0';
const BODY='body.canonical.v14',HEAD='head.canonical.v2',NAILS='body.nails.v14',BODY_MATERIAL='body.material.p23m',BODY_TEXTURES='body.textures.p23m';
export const BODY_SIGNATURE='4ed7f336dfc2ead62942bc4b8409ace649f1ccfd2c03d9d71219080ce53c685a';
export const HEAD_SIGNATURE='a72874d42279a14406eeb39f4dc893227436410054674788300fd745b436edc8';
export const BODY_UV_SIGNATURE='b49d7285c66d9df79e04d6b5aa3d27e4e088b38d7c426eeb8e865da09e44567a';
const EXPECTED={
 [BODY]:{type:'body',version:'1.4.0',topologyVersion:'body.v14',signature:BODY_SIGNATURE,vertexCount:43642,faceCount:54627,cornerCount:196242},
 [HEAD]:{type:'head',version:'1.0.0',topologyVersion:'2.0.0',signature:HEAD_SIGNATURE,vertexCount:19740,faceCount:19710,cornerCount:78302},
};
function check(ok,msg){if(!ok)throw new Error(msg);}
function clone(v){return structuredClone(v);}
function freeze(v){
 if(v&&typeof v==='object'&&!ArrayBuffer.isView(v)){
  for(const x of Object.values(v))freeze(x);
  Object.freeze(v);
 }
 return v;
}
export const SLOT_SCHEMA=freeze({
 body:{type:'body',required:true,defaultId:BODY,geometry:'independent'},
 head:{type:'head',required:true,defaultId:HEAD,geometry:'independent-candidate-preview'},
 nails:{type:'character',required:false,defaultId:NAILS,geometry:'carrier-attached-by-existing-body-engine'},
 bodyMaterial:{type:'material',required:false,defaultId:BODY_MATERIAL,material:'source-P23M-body-only'},
 bodyTextures:{type:'texture',required:false,defaultId:BODY_TEXTURES,material:'source-P23M-body-only; legacy face maps excluded'},
 headMaterial:{type:'material',required:false,defaultId:null,interfaceId:null,reason:'New V2 bake/identity-specific material adapter unavailable'},
 eyeL:{type:'eye',required:false,defaultId:null,interfaceId:'eye.v2.interface',reason:'New V2 fit not completed'},
 eyeR:{type:'eye',required:false,defaultId:null,interfaceId:'eye.v2.interface',reason:'New V2 fit not completed'},
 oral:{type:'oral',required:false,defaultId:null,interfaceId:'oral.v2.interface',reason:'New V2 fit not completed'},
 neck:{type:'neck-interface',required:false,defaultId:null,interfaceId:'neck.interface.v2',reason:'Interface descriptor only; no approved join'},
 hair:{type:'hair',required:false,defaultId:null,interfaceId:'hair.interface.v1',reason:'Future interface only'},
 clothing:{type:'clothing',required:false,defaultId:null,interfaceId:'clothing.interface.v1',reason:'Future interface only'},
});
function roleOf(a){
 const c=a.compatibility;
 if(a.status==='interface-only')return 'interface-only';
 if(c.legacyP18Only||c.usage==='archive-only')return 'archive-only';
 if(c.usage==='review-only')return 'review-only';
 if(a.id===BODY)return 'frozen-body';
 if(a.id===HEAD)return 'independent-head-candidate';
 if(a.id===NAILS)return 'body-nails';
 if(a.id===BODY_MATERIAL)return 'body-material';
 if(a.id===BODY_TEXTURES)return 'body-textures';
 if(a.id==='neck.interface.v2')return 'provisional-interface';
 if(a.id==='character.female.r1.preview')return 'descriptor-only';
 return 'support-data';
}
function describeRecord(value){
 const a=value.asset,c=a.compatibility;
 return freeze({...clone(a),role:roleOf(a),licenseInternalOnly:value.licenseInternalOnly,
  hasMesh:!!value.mesh,componentCount:value.components.size,
  attachmentEligible:false,
  previewEligible:[BODY,HEAD,NAILS,BODY_MATERIAL,BODY_TEXTURES].includes(a.id),
  componentIds:[...value.components.keys()].sort(),
 });
}
function holdsTopo(record,expected){
 const a=record.asset,m=record.mesh,t=a.topology;
 return a.type===expected.type&&a.version===expected.version&&a.topologyVersion===expected.topologyVersion&&m&&
  t.signature===expected.signature&&m.signature===expected.signature&&
  ['vertexCount','faceCount','cornerCount'].every(k=>m[k]===expected[k]&&t[k]===expected[k]);
}
function clonedMesh(m){if(!m)return null;return clone(m);}
function depHas(privateAssets,id,required){
 const seen=new Set();
 function visit(k){if(seen.has(k))return false;seen.add(k);return k===required||privateAssets.get(k).asset.dependencies.some(visit);}
 return visit(id);
}
function policyReason(a){
 const role=roleOf(a);
 if(['archive-only','review-only','interface-only','descriptor-only','provisional-interface'].includes(role))
  return `Asset ${a.id} is ${role}; cannot attach to the V2 assembly`;
 if(a.compatibility.assemblyEligible===false)return `Asset ${a.id} explicitly disallows assembly`;
 return null;
}
// This constructor is for ORIGINAL VERIFIED loader output. It defensively copies registration records
// and geometry, so callers cannot mutate the catalog after construction or contaminate the next load.
// B6 browser loader owns verified fresh fetch buffers. A module-private token
// permits avoiding a second complete 179MB copy only for that internal path.
// External constructors and custom readers keep the original defensive copy.
const INTERNAL_FETCH_OWNERSHIP=Symbol('internal verified fresh browser fetch');
export function createComponentCatalog(verified,ownershipToken=null){
 check(verified?.assets instanceof Map,'Original R1 verified bundle required');
 validateManifest(verified.manifest,{mode:'internal'});
 const fresh=ownershipToken===INTERNAL_FETCH_OWNERSHIP;
 const privateAssets=new Map([...verified.assets].map(([id,r])=>[id,{
   asset:fresh?r.asset:clone(r.asset),mesh:fresh?r.mesh:clonedMesh(r.mesh),components:fresh?r.components:clone(r.components),metadata:fresh?r.metadata:clone(r.metadata),
   records:fresh?r.records:clone(r.records),licenseInternalOnly:r.licenseInternalOnly,
 }]));
 function record(id){const r=privateAssets.get(id);check(r,`Unknown R1 asset ${id}`);return r;}
 check(privateAssets.size===verified.manifest.assets.length,'Verified asset count mismatch');
 for(const a of verified.manifest.assets){
  check(JSON.stringify(record(a.id).asset)===JSON.stringify(a),'Verified manifest/asset metadata mismatch '+a.id);
 }
 for(const [id,x] of Object.entries(EXPECTED)){
  check(holdsTopo(record(id),x),'R1 baseline topology or version mismatch: '+id);
  check(record(id).mesh.uv,'Canonical source UV unavailable '+id);
 }
 check(record(BODY).asset.status==='available'&&record(BODY).asset.compatibility.topologyState==='frozen','Body must be frozen');
 check(record(HEAD).asset.status==='provisional'&&record(HEAD).asset.compatibility.topologyState==='provisional','Head must remain provisional');
 check(record(HEAD).asset.compatibility.usage==='candidate-preview'&&record(HEAD).asset.compatibility.assemblyEligible===true,'V2 head preview status mismatch');
 check(record(NAILS).components.size===20,'Canonical nail component assets missing');
 check(record(NAILS).asset.compatibility.requiredBodyTopologySignature===BODY_SIGNATURE&&depHas(privateAssets,NAILS,BODY),'Nails require frozen body signature and dependency');
 check(record(BODY).asset.compatibility.uvSHA256===BODY_UV_SIGNATURE,'Body UV source signature mismatch');
 check(record(BODY_TEXTURES).asset.compatibility.bodyUVSHA256===BODY_UV_SIGNATURE&&depHas(privateAssets,BODY_TEXTURES,BODY),'Texture/body compatibility mismatch');
 check(record(BODY_TEXTURES).asset.compatibility.legacyFaceMapsArchivedNotAssigned===true,'Old face maps must remain unassigned');
 check(depHas(privateAssets,BODY_MATERIAL,BODY)&&depHas(privateAssets,BODY_MATERIAL,NAILS)&&depHas(privateAssets,BODY_MATERIAL,BODY_TEXTURES),'Body material dependency mismatch');
 const nc=record('neck.interface.v2').asset;
 check(nc.compatibility.assemblyEligible===false&&nc.compatibility.bodyTopologySignature===BODY_SIGNATURE&&nc.compatibility.headTopologySignature===HEAD_SIGNATURE,'Neck descriptor signature/status mismatch');
 check(nc.dependencies.includes(BODY)&&nc.dependencies.includes(HEAD),'Neck descriptor dependencies mismatch');
 const ids=[...privateAssets.keys()].sort();
 const inventory=freeze(ids.map(id=>describeRecord(record(id))));
 const defaultSlots=Object.fromEntries(Object.entries(SLOT_SCHEMA).map(([k,v])=>[k,v.defaultId]));
 function resolveSlots(request={}, {mode='preview'}={}){
  check(mode==='preview'||mode==='internal','Only independent internal preview is supported; no production or integrated assembly');
  check(request&&typeof request==='object'&&!Array.isArray(request),'Slot request must be an object');
  for(const key of Object.keys(request))check(Object.hasOwn(SLOT_SCHEMA,key),'Unknown component slot '+key);
  const chosen={...defaultSlots,...request},slots={};
  for(const [slot,schema] of Object.entries(SLOT_SCHEMA)){
   const id=chosen[slot];
   if(id===null){
    check(!schema.required,'Required slot '+slot+' cannot be empty');
    slots[slot]={id:null,type:schema.type,state:schema.interfaceId?'interface-only':'unassigned',interfaceId:schema.interfaceId??null,reason:schema.reason??'Optional slot omitted'};
    continue;
   }
   check(typeof id==='string','Invalid component ID '+slot);
   const r=record(id),a=r.asset;
   const forbid=policyReason(a);
   check(!forbid,forbid);
   check(a.type===schema.type,`Slot type mismatch: ${slot} requires ${schema.type}, got ${a.type}`);
   // The current release approves only these exact source assets/versions, no silent topology replacement.
   check(schema.defaultId===id,`No compatible approved payload in ${slot}: ${id}; explicit versioned replacement contract required`);
   if(slot==='head')check(r.mesh&&a.topology.signature===HEAD_SIGNATURE,'Incompatible head signature');
   if(slot==='body')check(r.mesh&&a.topology.signature===BODY_SIGNATURE,'Incompatible body signature');
   if(slot==='nails')check(a.compatibility.requiredBodyTopologySignature===record(chosen.body).mesh.signature,'Nail carrier signature mismatch');
   if(slot==='bodyTextures')check(record(chosen.body).asset.compatibility.uvSHA256===a.compatibility.bodyUVSHA256,'Texture UV compatibility mismatch');
   slots[slot]={id,type:a.type,state:slot==='head'?'candidate-preview':slot==='body'?'frozen-source':slot==='nails'?'carrier-source':slot==='bodyMaterial'||slot==='bodyTextures'?'source-only':'available',
     role:roleOf(a),version:a.version,topologyVersion:a.topologyVersion??null,topologySignature:a.topology?.signature??null,
     dependencies:[...a.dependencies],licenseInternalOnly:r.licenseInternalOnly};
  }
  if(chosen.bodyMaterial!==null)check(chosen.body===BODY&&chosen.nails===NAILS&&chosen.bodyTextures===BODY_TEXTURES,'Body material requires original body, nails and texture dependencies');
  return freeze({assemblyVersion:ASSEMBLY_VERSION,mode:'independent-preview',internalOnly:true,
   integrated:false,headTopologyState:'provisional',neckConnected:false,slots,
   omissions:Object.entries(slots).filter(([k,v])=>!v.id).map(([k,v])=>({slot:k,reason:v.reason,interfaceId:v.interfaceId})),
   warnings:['Body and head are independent canonical meshes; no joined/validated character.','Old eye/oral assets and hidden preview caps are not new V2 anatomy.','P23M body source materials only; no new face map or renderer equivalence.'],
  });
 }
 function describe(id){return describeRecord(record(id));}
 function list(){return inventory;}
 function mesh(id){return clonedMesh(record(id).mesh);}
 function meshes(id){return clone(record(id).components);}
 function readAsset(id){
   const r=record(id);return {asset:clone(r.asset),metadata:clone(r.metadata),records:clone(r.records),binary:new Map(r.records.filter(f=>!f.path.toLowerCase().endsWith('.json')).map(f=>[f.path,f.data.slice()])),licenseInternalOnly:r.licenseInternalOnly};
 }
 function json(id,roleOrPath){
   const r=record(id),candidates=r.records.filter(f=>f.path.toLowerCase().endsWith('.json')&&(f.path===roleOrPath||f.role===roleOrPath));
   check(candidates.length===1,'Missing or ambiguous JSON role/path: '+id+' '+roleOrPath);return clone(r.metadata.get(candidates[0].path));
 }
 function replaceSlot(snapshot,slot,id){
  check(snapshot?.assemblyVersion===ASSEMBLY_VERSION&&snapshot.mode==='independent-preview','Incompatible assembly snapshot');
  check(Object.hasOwn(SLOT_SCHEMA,slot),'Unknown component slot '+slot);
  const current=Object.fromEntries(Object.entries(snapshot.slots).map(([k,v])=>[k,v.id]));
  return resolveSlots({...current,[slot]:id});
 }
 return Object.freeze({version:ASSEMBLY_VERSION,describe,list,mesh,meshes,readAsset,json,resolveSlots,replaceSlot,sourceSummary:freeze({assetCount:privateAssets.size,totalFiles:verified.totalFiles,totalBytes:verified.totalBytes,loaderVersion:verified.manifest.version,bodySignature:BODY_SIGNATURE,headSignature:HEAD_SIGNATURE,bodyUVSignature:BODY_UV_SIGNATURE})});
}
export async function loadComponentCatalog(options={}){check(options.mode===undefined||options.mode==='internal','Component catalog is internal-only');return createComponentCatalog(await loadBundle({...options,mode:'internal'}));}
export async function loadBrowserComponentCatalog(url,options={}){check(options.mode===undefined||options.mode==='internal','Component catalog is internal-only');return createComponentCatalog(await loadBrowserBundle(url,{...options,mode:'internal'}),options.manifest?null:INTERNAL_FETCH_OWNERSHIP);}

// Declarative future attachment schema gate, no payload integration or anatomy guarantee.
// Explicitly validate synthetic or proposed contracts without registering them as real runtime assets.
export function validateFutureDescriptor(slot,descriptor){
 const schema=SLOT_SCHEMA[slot];
 check(['eyeL','eyeR','oral','headMaterial','hair','clothing'].includes(slot),'No proposed descriptor interface for '+slot);
 check(descriptor&&typeof descriptor==='object'&&!Array.isArray(descriptor),'Future descriptor object required');
 check(descriptor.formatVersion===ASSEMBLY_VERSION,'Future component format version mismatch');
 check(descriptor.slot===slot&&descriptor.type===schema.type,'Future slot/type mismatch');
 check(typeof descriptor.id==='string'&&/^[A-Za-z0-9][A-Za-z0-9._-]*$/.test(descriptor.id),'Future component ID malformed');
 check(typeof descriptor.version==='string'&&/^\d+\.\d+\.\d+$/.test(descriptor.version),'Future component version missing');
 check(descriptor.status==='provisional'&&descriptor.distributionPolicy==='internal-only','Future descriptor must remain provisional internal-only');
 check(descriptor.compatibility?.assemblyRole===slot,'Assembly role not explicitly declared');
 const expected=slot==='clothing'?BODY:HEAD;
 const sig=slot==='clothing'?BODY_SIGNATURE:HEAD_SIGNATURE;
 const topoVersion=EXPECTED[expected].topologyVersion;
 check(descriptor.compatibility.targetAssetId===expected&&descriptor.compatibility.targetTopologySignature===sig&&descriptor.compatibility.targetTopologyVersion===topoVersion,'Future target topology compatibility mismatch');
 check(Array.isArray(descriptor.dependencies)&&descriptor.dependencies.includes(expected),'Future target asset dependency missing');
 check(!descriptor.compatibility.legacyP18Only&&!['review-only','archive-only'].includes(descriptor.compatibility.usage),'Archived/review descriptor forbidden');
 if(slot==='eyeL'||slot==='eyeR')check(descriptor.compatibility.side===(slot==='eyeL'?'left':'right'),'Wrong eye side');
 return freeze({valid:true,slot,id:descriptor.id,role:slot,targetAssetId:expected,targetTopologySignature:sig,targetTopologyVersion:topoVersion,descriptorOnly:true,assemblyEligible:false,geometryVerified:false,reason:'Interface schema only; actual geometry adaptation/art review still required'});
}
