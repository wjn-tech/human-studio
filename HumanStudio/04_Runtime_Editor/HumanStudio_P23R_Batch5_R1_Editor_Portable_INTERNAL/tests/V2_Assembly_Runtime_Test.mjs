import fs from 'node:fs/promises';import path from 'node:path';import {fileURLToPath} from 'node:url';import assert from 'node:assert/strict';
import {loadV2Bundle,createIntegratedV2Assembly} from '../R1_Batch5/editor/v2-assembly.mjs';
import {loadComponentCatalog} from '../R1_Batch4/assembly/component-catalog.mjs';
import {createBodyRuntime} from '../R1_Batch3/runtime/body-runtime.mjs';
const base=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..'),b=base+'/R1_input/HumanStudio_R1/assets/bundle',v=base+'/V2_assets/v2_bundle';
const cat=await loadComponentCatalog({readFile:p=>fs.readFile(b+'/'+p)});
const pack=await loadV2Bundle({manifest:JSON.parse(await fs.readFile(v+'/manifest.json')),readFile:p=>fs.readFile(v+'/'+p),mode:'internal'});
const rt=await createBodyRuntime(p=>fs.readFile(base+'/R1_Batch3/'+p));
const a=await createIntegratedV2Assembly({catalog:cat,bodyRuntime:rt,v2Bundle:pack});
const poses=[{}, {height:1},{height:-1},{neck_length:.8},{neck_length:-.8},{shoulder_width:.8},{shoulder_width:-.8},{torso_length:.65},{leg_length:.7},{thigh_length:.55,calf_length:.45},{neck_width:.55,neck_depth:-.6},{body_width:.6,rib_depth:.4},{bust_volume:.65,waist:-.45},{height:-.45,torso_length:.3,neck_length:.3,glute_volume:.4,arm_length:.2}];
const eq=(x,y)=>x.length===y.length&&x.every((v,i)=>Object.is(v,y[i]));
const cases=[];
for(const p of poses){
 const expected=rt.evaluate(p,{nails:true,normals:true,measurements:true}),r=a.evaluate(p,{normals:true,measurements:true});
 assert.equal(r.v2Components.length,20);assert.equal(r.neck.maxGapM,0);
 assert(eq(r.components.body.geometry.positions,expected.v));assert(eq(r.components.body.geometry.cornerNormals,expected.cornerNormals));assert.deepEqual(r.measurements,expected.measurements);
 for(const nail of r.components.nails.components)assert(eq(nail.geometry.positions,expected.nails[nail.id]));
 const staticActors=a.actors();for(const row of r.v2Components){const rest=staticActors.get(row.id).geometry.positions;for(let i=0;i<rest.length;i++)assert.equal(row.geometry.positions[i],rest[i]+(i%3===2?expected.h:0));}
 assert(r.productionReady===false&&r.joined===false&&r.integrated===true&&r.components.head.attached===true);cases.push({p,headOffset:expected.h,neckGapMm:r.neck.maxGapMm,bodyBitExact:true,bodyNormalsBitExact:true,nailsBitExact:true,measuresExact:true,actors:20});
}
await assert.rejects(()=>createIntegratedV2Assembly({catalog:cat,bodyRuntime:rt,v2Bundle:pack,mode:'production'}));
await assert.rejects(()=>loadV2Bundle({manifest:pack.manifest,readFile:p=>fs.readFile(v+'/'+p),mode:'production'}));
const report={passed:true,cases,actualAssets:pack.assets.size,actualMeshes:a.actors().size,bodyParameters:rt.ids.length,productionRejected:true,source:'actual unchanged R1 B3 runtime + final P2.3R B4 exported actors, no sampled geometry',connectorNormals:'B4 angular donor interpolation; source default custom loop normals preserved; browser direct representation without Blender short2 quantization'};
await fs.writeFile(path.join(base,'tests/V2_Assembly_Runtime_Report.json'),JSON.stringify(report,null,2)+'\n');
console.log(JSON.stringify({passed:true,cases:cases.length,actualAssets:pack.assets.size,actualMeshes:a.actors().size,bodyParameters:rt.ids.length,maximumGap:Math.max(...cases.map(x=>x.neckGapMm)),productionRejected:true},null,2));
