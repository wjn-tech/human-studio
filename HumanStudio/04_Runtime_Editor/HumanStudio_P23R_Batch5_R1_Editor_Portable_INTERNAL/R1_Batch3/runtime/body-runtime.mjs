/** Human Studio R1 Batch 3: ordered native JS evaluation on immutable neutral data.
 * No Python process, no sampled-state lookup, no private assets. Geometry and inverse model separate.
 */
import {loadBase,evaluateBase,P22_IDS} from './base/p22.mjs';
import {buildTorso,applyBatch1,applyBatch2, B1_IDS,B2_IDS} from './torso/torso.mjs';
import {loadExtremityFields,applyBatch3,applyBatch4,applyBatch5,attachNails,B3_IDS,B4_IDS} from './extremities/index.mjs';
import {measurementContext,measure as measureSurface,measureWithPaths} from './measurements/index.mjs';
import {registry,ids,sliders,solve,rangeFor,ParameterState,paired,sideIds,canonicalId} from './parameters/index.mjs';
import {loadFrozenMesh,renderCornerArrays} from './frozen-mesh.mjs';
import {loadNormalFields,computeNormals} from './normals/index.mjs';
const stages=['p22','b1','b2','b3','b4','b5'];
const groups=[P22_IDS,B1_IDS,B2_IDS,B3_IDS,B4_IDS,ids.filter(k=>![...P22_IDS,...B1_IDS,...B2_IDS,...B3_IDS,...B4_IDS].includes(k))];
const keyFor=(p,stage)=>stage+':'+ids.filter(k=>p[k]).map(k=>k+'='+p[k]).join(';');
function copyResult(a){return {v:a.v.slice(),h:a.h};}
export async function createBodyRuntime(read,{cacheSize=8,production=false}={}){
 if(production)throw Error('Commercial production not cleared: internal-only R1 source assets');
 if(typeof read!=='function')throw Error('Versioned package reader required');
 // Independent canonical mesh and field exporter must agree bit-for-bit on neutral.
 const [mesh,baseFields,extremities]=await Promise.all([loadFrozenMesh(read),loadBase(read),loadExtremityFields(p=>read('runtime/extremities/'+p))]);
 const normalFields=await loadNormalFields(read,mesh);
 const base=baseFields.base,bodyRim=baseFields.bodyRim;
 if(extremities.manifest.sourceCanonicalSHA256!==baseFields.meta.sourceFiles['canonical/body.npz'])throw Error('Incompatible canonical source fingerprint');
 if(base.length!==mesh.positions.length||base.some((x,i)=>x!==mesh.positions[i])||extremities.count*3!==base.length||extremities.bodyRim.length!==bodyRim.length||extremities.bodyRim.some((x,i)=>x!==bodyRim[i]))throw Error('Incompatible canonical field data');
 const rimSet=new Set(bodyRim);if(rimSet.size!==bodyRim.length)throw Error('Invalid rim set');
 const ctx={baseFields,base,bodyRim,extremities,registry,torso:buildTorso(base)}, measurement=measurementContext(mesh.triangles,'b5');
 if(baseFields.headTop!==measurement.headTop)throw Error('Legacy measurement reference mismatch');
 const cache=new Map();let hits=0,misses=0;
 function deform(p={},stage='b5'){
  const si=stages.indexOf(stage);if(si<0)throw Error('Unknown stage: '+stage);
  p=sliders(p,stage);const key=keyFor(p,stage);
  if(cache.has(key)){hits++;const a=cache.get(key);cache.delete(key);cache.set(key,a);return copyResult(a);}
  misses++;
  let result=evaluateBase(p,ctx);
  if(si>=1){const amp=Object.fromEntries(B1_IDS.map(k=>[k,registry[k].amplitude_m]));const b=applyBatch1(result.v,p,ctx.torso,amp,result.h,bodyRim,base);result={v:b.body,h:b.headZ};}
  if(si>=2)result={v:applyBatch2(result.v,p,ctx.torso,bodyRim),h:result.h};
  if(si>=3)result=applyBatch3(result.v,result.h,p,ctx);
  if(si>=4)result=applyBatch4(result.v,result.h,p,ctx);
  if(si>=5)result=applyBatch5(result.v,result.h,p,ctx);
  if(result.v.length!==base.length||!Number.isFinite(result.h)||result.v.some(x=>!Number.isFinite(x)))throw Error('Invalid deformation output');
  if(cacheSize>0){cache.set(key,copyResult(result));while(cache.size>cacheSize)cache.delete(cache.keys().next().value);}
  return result;
 }
 const measure=(p={},stage='b5')=>{const {v,h}=deform(p,stage);return measureSurface(v,h,measurement,stage);};
 const paths=(p={},stage='b5')=>{const {v,h}=deform(p,stage);return measureWithPaths(v,h,measurement,stage);};
 const evaluate=(p={},options={})=>{
   const {v,h}=deform(p,options.stage??'b5');const a={v,h,topologySignature:mesh.meta.topology.signature};
   if(options.measurements)a.measurements=measureSurface(v,h,measurement,options.stage??'b5');
   if(options.nails)a.nails=attachNails(v,ctx);
   if(options.normals||options.render){const n=computeNormals(v,normalFields);a.normals=n.vertex;a.cornerNormals=n.corner;if(options.render)a.render=renderCornerArrays(mesh,v,n.vertex,n.corner);}
   return a;
 };
 function createState(){return new ParameterState({measure,apply:p=>{deform(p);},canonicalId});}
 // Return copies for all mutable canonical buffers.
 function canonical(){return {v:new Float64Array(base),bodyRim:bodyRim.slice(),triangles:mesh.triangles.slice(),faceCounts:mesh.faceCounts.slice(),cornerIndices:mesh.cornerIndices.slice(),uv:mesh.uv.slice(),triangleCorners:mesh.triangleCorners.slice(),normals:mesh.normals.slice(),cornerNormals:mesh.cornerNormals.slice(),topology:structuredClone(mesh.meta.topology)};}
 return Object.freeze({ids,registry,paired,sideIds,canonicalId,deform,measure,paths,evaluate,solve:(t,p)=>solve(t,p,measure),rangeFor,createState,canonical,cacheStats:()=>({hits,misses,size:cache.size}),clearCache:()=>{cache.clear();hits=misses=0;}});
}
export async function createBrowserBodyRuntime(baseURL=new URL('../',import.meta.url),options={}){
 const root=new URL(baseURL,globalThis.location?.href??import.meta.url);
 return createBodyRuntime(async rel=>{if(rel.split('/').some(s=>!s||s==='..'||s==='.')||rel.includes('\\'))throw Error('Invalid asset path');let r=await fetch(new URL(rel,root),{redirect:'error'});if(!r.ok)throw Error('Cannot load '+rel+': '+r.status);return r.arrayBuffer();},options);
}
