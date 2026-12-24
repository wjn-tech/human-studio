import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
import {createBodyRuntime} from '../../../B6_baseline/R1_Batch3/runtime/body-runtime.mjs';
import {loadBundle} from '../../../B6_baseline/R1_Batch4/assembly/r1-loader/asset-loader.mjs';
import {createMeshAdapter as baseline} from '../../../B6_baseline/R1_Batch4/adapters/humanoit/render/index.mjs';
import {createMeshAdapter as optimized} from '../../../B6_Work/R1_Batch4/adapters/humanoit/render/index.mjs';
const root=fileURLToPath(new URL('../../../',import.meta.url));
const model=await createBodyRuntime(rel=>fs.readFile(path.join(root,'B6_baseline/R1_Batch3',rel)));
const bundleRoot=path.join(root,'B6_baseline/R1_input/HumanStudio_R1/assets/bundle');
const manifest=JSON.parse(await fs.readFile(path.join(bundleRoot,'manifest.json')));
const bodyAsset=manifest.assets.find(x=>x.id==='body.canonical.v14'),nailsAsset=manifest.assets.find(x=>x.id==='body.nails.v14'),headAsset=manifest.assets.find(x=>x.id==='head.canonical.v2');
const verified=await loadBundle({readFile:rel=>fs.readFile(path.join(bundleRoot,rel)),manifest:{format:manifest.format,version:manifest.version,assets:[bodyAsset,nailsAsset,headAsset]}});
const body=model.canonical(),nails=verified.assets.get(nailsAsset.id).components,head=verified.assets.get(headAsset.id).mesh;
const states=[{}, {height:.35,waist:-.2,shoulder_width:.3}, {thumb_length:.27,thumb_length_l:.1,toe_length:.3}, {neck_length:.3,glute_projection:.22,pelvis_width:.26}, {height:-.3,waist:.4,forearm_length:-.2}, {}];
const poses=states.map(p=>model.evaluate(p,{normals:true,nails:true}));
const eqBytes=(a,b)=>Buffer.from(a.buffer,a.byteOffset,a.byteLength).equals(Buffer.from(b.buffer,b.byteOffset,b.byteLength));
const hash=a=>createHash('sha256').update(Buffer.from(a.buffer,a.byteOffset,a.byteLength)).digest('hex');
const same=(a,b)=>a.length===b.length&&a.every((x,i)=>x===b[i]);
function compare(a,b){
 for(const key of ['position','normal','uv','canonicalId'])assert.ok(eqBytes(a.geometry.attributes[key].array,b.geometry.attributes[key].array),'buffer mismatch '+key);
 assert.ok(eqBytes(a.geometry.index.array,b.geometry.index.array),'indices');
 assert.deepEqual(a.describe(),b.describe());
 assert.deepEqual(a.geometry.boundingBox.min.toArray(),b.geometry.boundingBox.min.toArray());
 assert.deepEqual(a.geometry.boundingBox.max.toArray(),b.geometry.boundingBox.max.toArray());
 assert.deepEqual(a.geometry.boundingSphere.center.toArray(),b.geometry.boundingSphere.center.toArray());
 assert.equal(a.geometry.boundingSphere.radius,b.geometry.boundingSphere.radius);
 assert.ok(eqBytes(a.canonicalEdges(),b.canonicalEdges()),'wire edges');
 assert.ok(eqBytes(a.canonicalIds(),b.canonicalIds()),'canonical IDs');
}
// Startup path timing separately from pose update; private snapshot validation.
const startup={baseline:[],optimized:[]};
for(let r=0;r<8;r++){
 for(const [key,make]of r%2?[['optimized',optimized],['baseline',baseline]]:[['baseline',baseline],['optimized',optimized]]){
  const t=performance.now();const x=make(body);startup[key].push(performance.now()-t);x.dispose();
 }
}
const a=baseline(body),b=optimized(body);
const headA=baseline(head),headB=optimized(head);
compare(headA,headB);headA.showWire(true);headB.showWire(true);assert.ok(eqBytes(headA.wire.geometry.index.array,headB.wire.geometry.index.array));
a.showWire(true);b.showWire(true);
compare(a,b);assert.ok(eqBytes(a.wire.geometry.index.array,b.wire.geometry.index.array));
// Generic synthetic surface: unused canonical point, open mixed polygons,
 // signed-zero normals, both exact bounds and repeated preview behavior.
 const synth={positions:new Float64Array([0,-0,0,1,0,0,1,1,0,0,1,0,2,.5,0,100,100,100]),faceCounts:new Uint32Array([4,3]),cornerIndices:new Uint32Array([0,1,2,3,1,4,2]),triangles:new Uint32Array([0,1,2,0,2,3,1,4,2]),triangleCorners:new Uint32Array([0,1,2,0,2,3,4,5,6]),uv:new Float32Array([0,0,1,0,1,1,0,1,2,0,3,.5,2,1]),cornerNormals:Float32Array.from({length:21},(_,i)=>i%3===2?1:-0)};
 const sa=baseline(synth),sb=optimized(synth);compare(sa,sb);
 const sv=synth.positions.slice();sv[0]=.3;sv[15]=101;
 for(const preview of [true,true,false,false]){const p=preview?{v:sv}:{v:sv,cornerNormals:synth.cornerNormals};sa.update(p,{allowGenericNormals:preview});sb.update(p,{allowGenericNormals:preview});compare(sa,sb);}
const exact=[];
for(const [i,p]of poses.entries()){
 for(const preview of [true,false]){
  const x=preview?{v:p.v}:p,o={allowGenericNormals:preview};
  a.update(x,o);b.update(x,o);compare(a,b);
  exact.push({state:states[i],preview,position:hash(b.geometry.attributes.position.array),normal:hash(b.geometry.attributes.normal.array),index:hash(b.geometry.index.array),uv:hash(b.geometry.attributes.uv.array)});
 }
}
const na=new Map([...nails].map(([id,s])=>[id,baseline(s,{allowGenericNormals:true})])),nb=new Map([...nails].map(([id,s])=>[id,optimized(s,{allowGenericNormals:true})]));
for(const pose of poses)for(const [id,s]of nails){
 const v=pose.nails[id],x=same(v,s.positions)?{v,normals:s.normals,cornerNormals:s.cornerNormals}:{v};
 na.get(id).update(x,{allowGenericNormals:true});nb.get(id).update(x,{allowGenericNormals:true});compare(na.get(id),nb.get(id));
}
const old=b.geometry.attributes.position.array.slice(),bad=poses[0].v.slice();bad[0]=NaN;
assert.throws(()=>b.update({v:bad,cornerNormals:poses[0].cornerNormals,normals:poses[0].normals}),/Invalid/);
assert.ok(eqBytes(old,b.geometry.attributes.position.array),'failed mutation must not alter buffer');
assert.throws(()=>b.update({v:poses[0].v}),/updated normals/);
function sample(fn,count=16){const arr=[];for(let i=0;i<count;i++){const t=performance.now();fn(i);arr.push(performance.now()-t);}return arr;}
function summary(a){const z=[...a].sort((a,b)=>a-b);return {n:z.length,median:z[Math.floor(z.length*.5)],p95:z[Math.min(z.length-1,Math.floor(z.length*.95))],max:z.at(-1)};}
const row=(mesh,i,preview)=>{const p=poses[i%poses.length];mesh.update(preview?{v:p.v}:p,{allowGenericNormals:preview});};
const timing={};
for(const mode of ['final','preview','previewThenFinal','bodyAndNails']){
 const plain=i=>{const preview=mode==='preview';row(a,i,preview);if(mode==='previewThenFinal')row(a,i,false);if(mode==='bodyAndNails'){for(const [id,s]of nails){const v=poses[i%poses.length].nails[id],x=same(v,s.positions)?{v,normals:s.normals,cornerNormals:s.cornerNormals}:{v};na.get(id).update(x,{allowGenericNormals:true});}}};
 const last=new Map([...nails].map(([id,s])=>[id,new Float64Array(s.positions)]));
 const fast=i=>{const preview=mode==='preview';row(b,i,preview);if(mode==='previewThenFinal')row(b,i,false);if(mode==='bodyAndNails'){for(const [id,s]of nails){const v=poses[i%poses.length].nails[id],prior=last.get(id);if(v.every((x,k)=>Object.is(x,prior[k])))continue;const x=same(v,s.positions)?{v,normals:s.normals,cornerNormals:s.cornerNormals}:{v};nb.get(id).update(x,{allowGenericNormals:true});prior.set(v);}}};
 // previewThenFinal specifically tests same-pose second final normal update.
 const baseCall=mode==='previewThenFinal'?(i=>{row(a,i,true);row(a,i,false);}):plain;
 const optCall=mode==='previewThenFinal'?(i=>{row(b,i,true);row(b,i,false);}):fast;
 for(let i=0;i<8;i++){baseCall(i);optCall(i);}
 const before=[],after=[];
 for(let r=0;r<4;r++){if(r%2){after.push(...sample(optCall));before.push(...sample(baseCall));}else{before.push(...sample(baseCall));after.push(...sample(optCall));}}
 timing[mode]={baseline:summary(before),optimized:summary(after),baselineSamples:before,optimizedSamples:after};
}
const report={status:'PASS',runtime:process.version,scope:'Actual B3 poses, Node CPU mesh adapter updates; no GPU rendering included. Geometry and pose generation excluded from timings.',exactBodyStates:exact.length,exactNailStates:poses.length*nails.size,exactHead:true,canonicalBodyEdges:b.describe().canonicalEdgeCount,canonicalHeadEdges:headB.describe().canonicalEdgeCount,failedMutationNoChange:true,syntheticUnusedVertexAndSignedZeroExact:true,construction:{baseline:summary(startup.baseline),optimized:summary(startup.optimized),samples:startup},exact,timing};
await fs.writeFile(new URL('./Adapter_Performance_Parity.json',import.meta.url),JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify({status:report.status,body:report.exactBodyStates,nails:report.exactNailStates,construction:report.construction,timing:Object.fromEntries(Object.entries(timing).map(([k,v])=>[k,{baseline:v.baseline,optimized:v.optimized}]))},null,2));
