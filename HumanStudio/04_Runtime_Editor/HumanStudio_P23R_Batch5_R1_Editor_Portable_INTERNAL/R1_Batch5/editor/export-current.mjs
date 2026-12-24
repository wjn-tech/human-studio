import {exportV2Components} from './v2-export.mjs';
/** R1 B5 browser export. Reuses audited B4 exportGeometry path unchanged.
 * Caller passes authoritative current B4 assembly evaluation with normals:true.
 * Body and V2 head are deliberately independent, and V2 head is original local geometry.
 */
import {makeStaticGeometry,staticGLB} from '../../R1_Batch4/adapters/humanoit/export/static-export.mjs';
const fixed={
 body:{id:'body.canonical.v14',signature:'4ed7f336dfc2ead62942bc4b8409ace649f1ccfd2c03d9d71219080ce53c685a',vertices:43642,faces:54627,corners:196242,triangles:86988,state:'frozen',label:'HumanStudio_BODY_current_STATIC_INTERNAL',filename:'HumanStudio_BODY_current_STATIC_INTERNAL.glb'},
 head:{id:'head.canonical.v2',signature:'a72874d42279a14406eeb39f4dc893227436410054674788300fd745b436edc8',vertices:19740,faces:19710,corners:78302,triangles:38882,state:'provisional',label:'HumanStudio_HEAD_V2_independent_STATIC_INTERNAL',filename:'HumanStudio_HEAD_V2_independent_STATIC_INTERNAL.glb'},
};
function requireThat(ok,msg){if(!ok)throw Error(msg);}
function parameterSnapshot(p){
 if(!p)return {};
 requireThat(typeof p==='object'&&!Array.isArray(p),'invalid current parameter snapshot');
 const a={};for(const [k,v] of Object.entries(p)){
   requireThat(/^[a-z0-9_]+$/.test(k)&&typeof v==='number'&&Number.isFinite(v)&&v>=-1&&v<=1,'invalid parameter snapshot '+k);
   a[k]=v;
 }return a;
}
function requireCurrent(isCurrent){
 if(typeof isCurrent==='function'&&!isCurrent())throw Error('Export cancelled: current pose changed before download. Retry from latest evaluated pose.');
}
function sha256(buffer){return crypto.subtle.digest('SHA-256',buffer).then(d=>Array.from(new Uint8Array(d),x=>x.toString(16).padStart(2,'0')).join(''));}
function parseGLBHeader(bytes, expected){
 const v=new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength);
 requireThat(bytes.byteLength>=28&&v.getUint32(0,true)===0x46546c67&&v.getUint32(4,true)===2&&v.getUint32(8,true)===bytes.byteLength,'Invalid GLB header');
 const n=v.getUint32(12,true);
 requireThat(v.getUint32(16,true)===0x4e4f534a&&20+n<=bytes.byteLength,'Invalid GLB JSON section');
 const j=JSON.parse(new TextDecoder().decode(bytes.subarray(20,20+n)));
 const p=j.meshes?.[0]?.primitives?.[0];
 requireThat(j.meshes?.length===1&&j.meshes[0].primitives?.length===1&&p&&!j.skins&&!j.animations&&!p.targets,'Export is not an independent static mesh');
 const N=j.accessors[p.attributes.POSITION]?.count,tri=j.accessors[p.indices]?.count;
 requireThat(N===expected.corners&&tri===expected.triangles*3,'Export count changed unexpectedly');
 for(const key of ['NORMAL','TEXCOORD_0','_HS_VERTEX_ID','_HS_CORNER_ID','_HS_U','_HS_V','_HS_NX','_HS_NY','_HS_NZ'])
   requireThat(j.accessors[p.attributes[key]]?.count===N,'Missing export attribute '+key);
 return {renderVertices:N,triangleCount:tri/3};
}
export function downloadGLB(blob,filename){
 requireThat(typeof document!=='undefined'&&typeof URL.createObjectURL==='function'&&blob instanceof Blob,'Browser download requires a live document');
 const url=URL.createObjectURL(blob),a=document.createElement('a');
 a.style.display='none';a.href=url;a.download=filename;a.rel='noopener';document.body.append(a);
 try{a.click();}finally{a.remove();setTimeout(()=>URL.revokeObjectURL(url),60000);}
}
export async function exportCurrent(assemblyResult,{part='body',parameters,revision=null,download=false,isCurrent,v2Bundle,bodyTextures,bodyAssetRoot}={}){
 if(assemblyResult?.integrated&&(part==='full'||part==='head'))return exportV2Components(assemblyResult,{part,parameters,revision,download,isCurrent,v2Bundle,bodyTextures,bodyAssetRoot});
 requireCurrent(isCurrent);
 const expected=fixed[part];requireThat(expected,'Export only supports separate body or V2 head');
 requireThat(assemblyResult?.joined===false&&assemblyResult.productionReady===false,'Expected independent preview assembly only');
 const comp=assemblyResult.components?.[part],g=part==='head'?comp?.localGeometry:comp?.geometry;
 requireThat(comp?.id===expected.id&&g?.signature===expected.signature,'Current geometry does not match audited canonical asset');
 requireThat(part==='body'?comp.canonical===true:comp.canonicalTopologyCandidate===true&&comp.attached===false,'Unexpected component topology state');
 requireThat(g.positions?.length===expected.vertices*3&&g.faceCounts?.length===expected.faces&&g.cornerIndices?.length===expected.corners&&g.uv?.length===expected.corners*2&&g.cornerNormals?.length===expected.corners*3&&g.triangleCorners?.length===expected.triangles*3&&g.triangles?.length===g.triangleCorners?.length,'Current geometry or normals unavailable; wait for current quality evaluation');
 requireThat(g.triangles.every((v,i)=>v===g.cornerIndices[g.triangleCorners[i]]),'Source corner mapping invalid');
 requireThat(revision===null||Number.isSafeInteger(revision)&&revision>=0,'Invalid pose revision');
 const p=parameterSnapshot(parameters);
 const scope=part==='body'?'Current authoritative B3 body shell only; nail plates and head not included; no rig, no material equivalence.':'Independent provisional V2 head core at source-local geometry; no neck placement, legacy eye/oral, material or identity change.';
 // makeStaticGeometry copies current vertices, UVs, normal streams and triangle index;
 // no asynchronous mutable state is read after this point.
 const geometry=makeStaticGeometry(g);
 try{
   const buffer=await staticGLB(geometry,{previewLabel:expected.label,assetId:expected.id,topologySignature:expected.signature,sourceTopologyState:expected.state,sourceCanonicalVertices:expected.vertices,sourceCanonicalFaces:expected.faces,scope,poseRevision:revision,parameters:part==='body'?p:{},headPlacement:'not applied; V2 independent'});
   const bytes=new Uint8Array(buffer),counts=parseGLBHeader(bytes,expected),digest=await sha256(buffer);
   requireCurrent(isCurrent);
   const blob=new Blob([bytes],{type:'model/gltf-binary'});
   const filename=expected.filename;
   if(download)downloadGLB(blob,filename);
   return {part,assetId:expected.id,filename,bytes,blob,sha256:digest,byteLength:bytes.byteLength,topologySignature:expected.signature,revision,parameters:part==='body'?p:{},scope,downloaded:!!download,...counts};
 }finally{geometry.dispose();}
}
