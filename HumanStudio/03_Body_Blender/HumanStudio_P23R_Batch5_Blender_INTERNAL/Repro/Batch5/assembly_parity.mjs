import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import assert from 'node:assert/strict';
import {createBodyRuntime} from '../editor/R1_Batch3/runtime/body-runtime.mjs';
import {loadComponentCatalog} from '../editor/R1_Batch4/assembly/component-catalog.mjs';
import {loadV2Bundle,createIntegratedV2Assembly} from '../editor/R1_Batch5/editor/v2-assembly.mjs';
const R=fileURLToPath(new URL('./',import.meta.url)), E=path.resolve(R,'../editor');
const read=(p)=>rel=>fs.readFile(path.resolve(p,rel));
const original=path.join(E,'R1_input/HumanStudio_R1/assets/bundle');
const catalog=await loadComponentCatalog({readFile:read(original),mode:'internal'});
const bundle=await loadV2Bundle({readFile:read(path.join(E,'V2_assets/v2_bundle')),mode:'internal'});
const model=await createBodyRuntime(read(path.join(E,'R1_Batch3')));
const a=await createIntegratedV2Assembly({catalog,bodyRuntime:model,v2Bundle:bundle,mode:'internal'});
const neutral=a.evaluate({},{normals:true,measurements:true});
assert.equal(neutral.v2Components.length,20);
assert(neutral.integrated && !neutral.productionReady);
const map=new Map(neutral.v2Components.map(x=>[x.id,x]));
const fixes=[{}, {height:-.65},{height:.65},{neck_length:-.75},{neck_length:.75},{neck_width:-.75},{neck_width:.75},{neck_depth:-.75},{neck_depth:.75},{torso_length:.6,shoulder_width:.54,neck_length:-.42},{torso_length:-.6,shoulder_width:-.54,neck_width:.46},{height:.52,neck_depth:.58,shoulder_width:.48}];
const oracle=JSON.parse(await fs.readFile(path.join(R,'../../B5_input/oracle/R1_Batch3/reference/fixtures.json'),'utf8'));
const combos=oracle.cases.filter(x=>x.expected_status==='accepted'&&x.kind==='legal_combination_candidate').slice(0,24).map(x=>x.sliders);
const asym=oracle.cases.filter(x=>x.expected_status==='accepted'&&x.kind.includes('asym')).slice(0,12).map(x=>x.sliders);
const cases=[...fixes,...model.ids.flatMap(k=>[-1,1].map(x=>({[k]:x}))),...combos,...asym];
function exact(x,y){return x.length===y.length&&x.every((v,i)=>v===y[i])}
let maxGap=0,maxRigid=0,rows=[];
for(const q of cases){
 const p=a.evaluate(q,{normals:true,measurements:true});
 const b=model.evaluate(q,{measurements:true,nails:true});
 assert(exact(p.components.body.geometry.positions,b.v));
 assert.equal(p.headOffsetLegacyM,b.h);
 assert.equal(p.v2Components.length,20);assert.equal(p.components.nails.components.length,20);
 assert.deepEqual(p.measurements,b.measurements);
 for(const x of p.v2Components){
  const y=map.get(x.id);assert(y);assert(exact(x.geometry.cornerIndices,y.geometry.cornerIndices));assert(exact(x.localGeometry.positions,y.localGeometry.positions));
  if(x.geometry.uv)assert(exact(x.geometry.uv,y.geometry.uv));
  for(let j=0;j<x.geometry.positions.length;j++){let d=Math.abs(x.geometry.positions[j]-y.geometry.positions[j]-(j%3===2?b.h:0));maxRigid=Math.max(maxRigid,d)}
 }
 for(const x of p.components.nails.components)assert(exact(x.geometry.positions,b.nails[x.id]));
 maxGap=Math.max(maxGap,p.neck.maxGapMm);assert(p.neck.maxGapMm<.001);
 rows.push({params:q,headOffsetM:b.h,gapMm:p.neck.maxGapMm,all20V2Rigid:true,nailMatch:true});
}
assert(maxRigid<2e-7);
const reset=a.evaluate({},{normals:true,measurements:true});
assert(reset.v2Components.every(x=>exact(x.geometry.positions,map.get(x.id).geometry.positions)));
assert(exact(reset.components.body.geometry.positions,neutral.components.body.geometry.positions));
await assert.rejects(()=>createIntegratedV2Assembly({catalog,bodyRuntime:model,v2Bundle:bundle,mode:'production'}));
const report={status:'PASS',cases:rows.length,bodyControls:92,v2Components:map.size,nails:20,maxGapMm:maxGap,maxRigidErrorM:maxRigid,exactNeutralReset:true,productionRejected:true,rows};
await fs.writeFile(path.join(R,'V2_Assembly_Parity_Report.json'),JSON.stringify(report,null,2));console.log({...report,rows:undefined});
