/** Independent offline parser for *downloaded browser* GLBs.
 * Reads frozen B1-2 assets and native B3 current state; does not invoke exporter.
 */
import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {createHash} from 'node:crypto';

const here=path.dirname(fileURLToPath(import.meta.url)),root=path.resolve(here,'../../..');
const outdir=process.argv[2]?path.resolve(process.argv[2]):path.join(here,'final');
const input=JSON.parse(await fs.readFile(path.join(outdir,'Browser_Multi_Export_Report.json'),'utf8'));
const baseline=path.resolve(process.argv[3]??path.join(root,'B6_baseline'));
const testedRoot=path.resolve(process.argv[4]??input.packageRoot);
const bundle=path.join(baseline,'R1_input/HumanStudio_R1/assets/bundle');
const manifest=JSON.parse(await fs.readFile(path.join(bundle,'manifest.json'),'utf8'));
const sha=b=>createHash('sha256').update(b).digest('hex');
function must(x,m){if(!x)throw Error(m)}
function bytes(a){return Buffer.from(a.buffer,a.byteOffset,a.byteLength)}
async function loadFrozen(id){
 const a=manifest.assets.find(x=>x.id===id);must(a?.license.status==='internal-only','expected original internal-only asset');
 const types={positions:Float32Array,faceCounts:Uint32Array,cornerIndices:Uint32Array,triangleCorners:Uint32Array,triangles:Uint32Array,cornerNormals:Float32Array,uv:Float32Array};
 const obj={asset:a};
 for(const [key,Type] of Object.entries(types)){
   const f=a.files.find(x=>x.role==='mesh.'+key);must(f,'missing role '+key);
   const b=await fs.readFile(path.join(bundle,f.path));must(b.length===f.bytes&&sha(b)===f.sha256,'frozen payload digest '+f.path);obj[key]=new Type(b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength));
 }
 must(sha(Buffer.concat([bytes(obj.faceCounts),bytes(obj.cornerIndices)]))===a.topology.signature,'source topology mismatch');
 must(obj.triangles.every((x,i)=>x===obj.cornerIndices[obj.triangleCorners[i]]),'triangle corner mapping mismatch');
 return obj;
}
function glbDecode(b){
 must(b.readUInt32LE(0)===0x46546c67&&b.readUInt32LE(4)===2&&b.readUInt32LE(8)===b.length,'GLB header');
 const jl=b.readUInt32LE(12);must(b.readUInt32LE(16)===0x4e4f534a,'JSON chunk');
 const doc=JSON.parse(b.subarray(20,20+jl).toString('utf8'));
 const bl=20+jl;must(b.readUInt32LE(bl+4)===0x004e4942,'BIN chunk');
 const bin=b.subarray(bl+8,bl+8+b.readUInt32LE(bl));
 function getter(i){const a=doc.accessors[i],v=doc.bufferViews[a.bufferView],size={SCALAR:1,VEC2:2,VEC3:3,VEC4:4}[a.type];
   const Type={5126:Float32Array,5125:Uint32Array,5123:Uint16Array,5121:Uint8Array}[a.componentType];must(Type&&size,'unsupported accessor');
   const B=Type.BYTES_PER_ELEMENT,step=v.byteStride??B*size,start=(v.byteOffset??0)+(a.byteOffset??0),d=new DataView(bin.buffer,bin.byteOffset,bin.length),r=new Type(a.count*size);
   for(let j=0;j<a.count;j++)for(let k=0;k<size;k++){const off=start+j*step+k*B;r[j*size+k]=Type===Float32Array?d.getFloat32(off,true):Type===Uint32Array?d.getUint32(off,true):Type===Uint16Array?d.getUint16(off,true):d.getUint8(off);}
   return r;
 }return {doc,getter};
}
function delta(a,b){must(a.length===b.length,'array length');let z=0;for(let i=0;i<a.length;i++)z=Math.max(z,Math.abs(a[i]-b[i]));return z}
must(input.status==='PASS'&&input.scenarios?.length===4,'Actual browser QA did not complete');
const createModel=async base=>{const rt=path.join(base,'R1_Batch3');const {createBodyRuntime}=await import(pathToFileURL(path.join(rt,'runtime/body-runtime.mjs')));return createBodyRuntime(async rel=>fs.readFile(path.join(rt,rel)));};
const runtime=await createModel(baseline),tested=await createModel(testedRoot);
const body=await loadFrozen('body.canonical.v14'),head=await loadFrozen('head.canonical.v2');
must(delta(runtime.canonical().v,body.positions)===0,'runtime baseline mismatch');
const testedBundle=path.join(testedRoot,'R1_input/HumanStudio_R1/assets/bundle');
must(sha(await fs.readFile(path.join(testedBundle,'manifest.json')))===sha(await fs.readFile(path.join(bundle,'manifest.json'))),'manifest changed');
for(const src of [body,head])for(const file of src.asset.files){const raw=await fs.readFile(path.join(testedBundle,file.path));must(sha(raw)===file.sha256&&raw.length===file.bytes,'frozen source file mutated '+file.path);}
must(delta(tested.canonical().v,body.positions)===0,'tested runtime rest changed');
const reports=[];
for(const scenario of input.scenarios){
 const {part,parameters:params}=scenario;
 must(params&&Object.values(params).some(x=>x!==0),'Browser test must download an actual non-neutral pose');
 const pose=runtime.evaluate(params,{normals:true}),opt=tested.evaluate(params,{normals:true});
 const parity={bodyPositions:delta(pose.v,opt.v),cornerNormals:delta(pose.cornerNormals,opt.cornerNormals),legacyHeadOffset:Math.abs(pose.h-opt.h)};
 must(parity.bodyPositions===0&&parity.cornerNormals===0&&parity.legacyHeadOffset===0,'tested native runtime differs from frozen B5 oracle');
 const source=part==='body'?body:head,v=part==='body'?pose.v:head.positions,n=part==='body'?pose.cornerNormals:head.cornerNormals;
 const fn=scenario.filename;must(!fn.includes('/')&&!fn.includes('\\'),'unsafe filename');
 const b=await fs.readFile(path.join(outdir,fn));must(sha(b)===scenario.sha256&&b.length===scenario.byteLength,'downloaded bytes differ from actual browser event');const {doc,getter}=glbDecode(b),p=doc.meshes[0].primitives[0];
 must(doc.meshes.length===1&&!doc.skins&&!doc.animations&&!p.targets,'not geometry-only');
 const extras=doc.nodes.find(o=>o.mesh!==undefined).extras;
 must(extras.assetId===source.asset.id&&extras.topologySignature===source.asset.topology.signature&&extras.distributionPolicy==='internal-only','metadata asset mismatch');
 must(extras.poseRevision===scenario.revision,'export revision differs from active browser state');
 if(part==='body'){
   for(const k of new Set([...Object.keys(params),...Object.keys(extras.parameters)]))must((params[k]??0)===(extras.parameters[k]??0),'browser body parameter metadata mismatch '+k);
 }else must(!Object.keys(extras.parameters).length&&extras.headPlacement.startsWith('not applied'),'head export applied body placement/params');
 const pos=getter(p.attributes.POSITION),norm=getter(p.attributes.NORMAL),uv=getter(p.attributes.TEXCOORD_0),rawU=getter(p.attributes._HS_U),rawV=getter(p.attributes._HS_V),rawNX=getter(p.attributes._HS_NX),rawNY=getter(p.attributes._HS_NY),rawNZ=getter(p.attributes._HS_NZ),vid=getter(p.attributes._HS_VERTEX_ID),cid=getter(p.attributes._HS_CORNER_ID),idx=getter(p.indices);
 must(vid.every((x,i)=>x===source.cornerIndices[i])&&cid.every((x,i)=>x===i),'canonical IDs mismatch');
 must(delta(idx,source.triangleCorners)===0,'corner triangles changed');
 let maxPos=0,maxNormal=0,maxStdUV=0,maxRawN=0,maxRawUV=0,maxRoundoff=0;
 for(let i=0;i<vid.length;i++){
  let j=3*i,k=3*vid[i];for(const [a,z] of [[0,v[k]],[1,v[k+2]],[2,-v[k+1]]]){
    maxPos=Math.max(maxPos,Math.abs(pos[j+a]-Math.fround(z)));maxRoundoff=Math.max(maxRoundoff,Math.abs(pos[j+a]-z));
  }
  for(const [a,z,raw] of [[0,n[j],rawNX[i]],[1,n[j+2],rawNY[i]],[2,-n[j+1],rawNZ[i]]]){
    maxNormal=Math.max(maxNormal,Math.abs(norm[j+a]-Math.fround(z)));maxRawN=Math.max(maxRawN,Math.abs(raw-Math.fround(z)));
  }
  maxStdUV=Math.max(maxStdUV,Math.abs(uv[2*i]-source.uv[2*i]),Math.abs((1-uv[2*i+1])-source.uv[2*i+1]));
  maxRawUV=Math.max(maxRawUV,Math.abs(rawU[i]-source.uv[2*i]),Math.abs(rawV[i]-source.uv[2*i+1]));
 }
 must(maxPos===0&&maxRawUV===0&&maxRawN===0&&maxStdUV<=1e-7&&maxNormal<=1e-6,'Downloaded GLB differs from exact active geometry');
 const label=fn.replace(/\.glb$/,'');
 const reference={label,scope:extras.scope,sourceTopology:source.asset.topology,positionsPath:label+'.positions.f32',normalsPath:label+'.cornerNormals.f32',uvPath:label+'.uv.f32',indicesPath:label+'.cornerIndices.u32',trianglesPath:label+'.triangleCorners.u32',assetId:source.asset.id};
 for(const [field,a] of [['positions',new Float32Array(v)],['normals',new Float32Array(n)],['uv',source.uv],['indices',source.cornerIndices],['triangles',source.triangleCorners]])await fs.writeFile(path.join(outdir,reference[field+'Path']),bytes(a));
 reports.push({label,name:scenario.name,part,parameters:params,baselineVsTestedRuntimeParity:parity,nonneutral:delta(pose.v,body.positions)>0,sourceAsset:source.asset.id,sourceTopology:source.asset.topology,scope:extras.scope,path:fn,sha256:sha(b),bytes:b.length,revision:extras.poseRevision,canonicalIDsExact:true,cornerIDsExact:true,triangleCornerOrderExact:true,rawUVExact:true,rawNormalExact:true,standardNormalMaxComponentError:maxNormal,standardUVMaxError:maxStdUV,glbPositionVsF32Exact:true,maxSourceF64RoundingM:maxRoundoff,renderVertexCount:pos.length/3,triangleCount:idx.length/3,skinMorphAnimation:false,reference});
}
must(reports.every(r=>r.nonneutral),'expected actual current body state change from baseline');
const report={passed:true,source:'Actual browser-downloaded files; independently decoded GLB against baseline frozen B3 runtime current parameter states, and tested optimized runtime parity',browserScenarios:input.scenarios.map(s=>s.description),sourceAssetsSHA256VerifiedUnchanged:true,materials:'geometry-only clay preview; no P23M material equivalence',reports};
await fs.writeFile(path.join(outdir,'GLB_Export_Report.json'),JSON.stringify(report,null,2)+'\n');
console.log(JSON.stringify({passed:true,parts:reports.map(r=>({name:r.name,part:r.part,rawUVExact:r.rawUVExact,rawNormalExact:r.rawNormalExact,glbPositionVsF32Exact:r.glbPositionVsF32Exact,baselineVsTestedRuntimeParity:r.baselineVsTestedRuntimeParity}))},null,2));
