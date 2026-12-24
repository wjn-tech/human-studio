import fs from 'node:fs/promises';import path from 'node:path';import {fileURLToPath} from 'node:url';import assert from 'node:assert/strict';
const root=fileURLToPath(new URL('../../../',import.meta.url));
const {createEditorController}=await import('../../../B6_Work/R1_Batch5/editor/controller.mjs');
const {loadComponentCatalog}=await import('../../../B6_baseline/R1_Batch4/assembly/component-catalog.mjs');
const {createCharacterAssembly}=await import('../../../B6_baseline/R1_Batch4/assembly/character-assembly.mjs');
const {createBodyRuntime}=await import('../../../B6_baseline/R1_Batch3/runtime/body-runtime.mjs');
const baseline=path.join(root,'B6_baseline');
const [catalog,bodyRuntime]=await Promise.all([loadComponentCatalog({readFile:p=>fs.readFile(path.join(baseline,'R1_input/HumanStudio_R1/assets/bundle',p))}),createBodyRuntime(p=>fs.readFile(path.join(baseline,'R1_Batch3',p)))]);
const real=await createCharacterAssembly({catalog,bodyRuntime});
let evaluateCalls=0;
const wrappedRuntime={...real.bodyRuntime,evaluate(...a){evaluateCalls++;return real.bodyRuntime.evaluate(...a);}};
const controller=await createEditorController({assembly:{...real,bodyRuntime:wrappedRuntime},settleMs:80});
const rows=[];const test=(name,fn)=>Promise.resolve().then(fn).then(details=>{rows.push({name,passed:true,details});console.log('PASS',name);}).catch(e=>{rows.push({name,passed:false,error:e.stack});console.log('FAIL',name,e.message);});
await controller.waitForQuality();
await test('Filtered state listeners skip preview and full geometry payload',async()=>{
 const kinds=[],geometry=[];const u=controller.subscribe(e=>{kinds.push(e.type);geometry.push(Object.hasOwn(e,'result')||Object.hasOwn(e,'pose'));},{types:['state','quality','error'],includeResult:false,includePose:false});controller.set('height',.2);await controller.waitForQuality();u();
 assert(!kinds.includes('preview')&&kinds.includes('quality')&&geometry.every(x=>!x));return {events:kinds};
});
await test('Default full subscribers never share mutable state/result/pose',async()=>{
 let gotPreview=false,gotQuality=false;
 const a=controller.subscribe(e=>{e.state.sliders.height=99;if(e.type==='preview')e.result.v[0]=99;if(e.type==='quality'){e.result.components.body.geometry.positions[0]=99;e.pose.v[0]=99;e.pose.measurements.height=99;}});
 const b=controller.subscribe(e=>{assert(e.state.sliders.height!==99);if(e.type==='preview'){assert(e.result.v[0]!==99);gotPreview=true;}if(e.type==='quality'){assert(e.result.components.body.geometry.positions[0]!==99&&e.pose.v[0]!==99&&e.pose.measurements.height!==99);gotQuality=true;}});
 controller.set('height',.3);const q=await controller.waitForQuality();a();b();assert(gotPreview&&gotQuality);assert(q.pose.v[0]!==99);return {height:q.pose.measurements.height};
});
await test('Begin/end drag reuse exactly identical previously validated shape; still one geometry call on distinct change',async()=>{
 const n=evaluateCalls;controller.beginDrag();assert.equal(evaluateCalls,n);
 controller.set('height',.41);assert.equal(evaluateCalls,n+1);
 const before=controller.getPreview();controller.endDrag();assert.equal(evaluateCalls,n+1);
 const q=await controller.waitForQuality();assert(q.pose.v.every((x,i)=>Object.is(x,before.result.v[i])));
 controller.undo();assert(Math.abs(controller.getState().sliders.height-.3)<1e-6);
 controller.redo();assert(Math.abs(controller.getState().sliders.height-.41)<1e-6);
 await controller.waitForQuality();return {dragTransitionEvalCalls:evaluateCalls-n,distinctPreviewEvalCalls:1,undoRedoChecked:true};
});
await test('Measurement-only internals report current exact geometry without exposing arrays',async()=>{
 controller.reset();await controller.waitForQuality();
 const sol=await controller.solveTargets({height:172.5},{unit:'cm'}),q=await controller.waitForQuality();assert(Math.abs(sol.measured.height-1.725)<=.0003+1e-8);assert.equal(sol.revision,q.revision);assert.equal(sol.measured.height,q.pose.measurements.height);
 const preset=await controller.exportPreset();assert.equal(preset.measured_si.height,q.pose.measurements.height);preset.measured_si.height=99;assert.notEqual(controller.getState().measurements.height,99);
 return {targetCm:172.5,actualCm:q.pose.measurements.height*100};
});
await test('Rejected conditional value retains state and exact quality; subscription error includes no geometry',async()=>{
 const prior=controller.getState();let eOut;const u=controller.subscribe(e=>{eOut=e;},{types:['error'],includeResult:false,includePose:false});
 assert.throws(()=>controller.set('height',2));u();assert.equal(prior.revision,controller.getState().revision);assert.deepEqual(prior.sliders,controller.getState().sliders);
 assert(eOut?.type==='error'&&!Object.hasOwn(eOut,'result')&&!Object.hasOwn(eOut,'pose'));return true;
});
controller.dispose();
const report={status:rows.every(x=>x.passed)?'PASS':'FAIL',scope:'actual baseline native runtime & verified assembly, optimized controller only',rows};
await fs.writeFile(new URL('./Editor_Controller_Isolation_Report.json',import.meta.url),JSON.stringify(report,null,2)+'\n');
if(report.status!=='PASS')process.exitCode=1;
