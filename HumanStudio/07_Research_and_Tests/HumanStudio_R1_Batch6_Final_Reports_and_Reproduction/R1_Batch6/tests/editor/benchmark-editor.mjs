/* A/B benchmark: identical unmodified B5 portable runtime/renderer/asset files;
   serve only the three authorized editor source overrides for optimized condition.
   Actual Chromium editor and real body runtime; loopback only, no proxy. */
import fs from 'node:fs/promises';import path from 'node:path';import http from 'node:http';import {fileURLToPath,pathToFileURL} from 'node:url';import assert from 'node:assert/strict';import {createRequire} from 'node:module';
const root=fileURLToPath(new URL('../../../',import.meta.url)),base=path.join(root,'B6_baseline'),work=path.join(root,'B6_Work');
const req=createRequire(path.join(root,'B6_browser/package.json')),sparticuz=(await import(pathToFileURL(req.resolve('@sparticuz/chromium')))).default,{chromium}=req('playwright-core');
const out=path.dirname(fileURLToPath(import.meta.url));const overrides=new Set(['R1_Batch5/editor/controller.mjs','R1_Batch5/editor/body-panel.mjs','R1_Batch5/editor/inspector.mjs']);
const allowed=['R1_Batch5/editor/','R1_Batch3/runtime/','R1_Batch3/assets/','R1_Batch4/assembly/','R1_Batch4/adapters/','R1_Batch4/node_modules/three/','R1_input/HumanStudio_R1/assets/bundle/'];
const mime={'.mjs':'application/javascript','.js':'application/javascript','.html':'text/html; charset=UTF-8','.css':'text/css','.json':'application/json','.png':'image/png','.jpg':'image/jpeg','.jpeg':'image/jpeg','.webp':'image/webp'};
async function serve(optimized){
 const server=http.createServer(async(request,res)=>{try{
  const rel=decodeURIComponent(new URL(request.url,'http://127.0.0.1').pathname).slice(1);
  if(!['GET','HEAD'].includes(request.method)||rel.split('/').some(x=>!x||x==='.'||x==='..')||rel.includes('\\')||!allowed.some(p=>rel.startsWith(p)))throw Error('restricted fixture path');
  const dir=optimized&&overrides.has(rel)?work:base;
  const filename=path.resolve(dir,rel),real=await fs.realpath(filename);
  if(!real.startsWith(dir+path.sep))throw Error('path');
  const bytes=await fs.readFile(real);
  res.writeHead(200,{'Content-Type':mime[path.extname(real)]??'application/octet-stream','Cache-Control':'no-store'});res.end(request.method==='HEAD'?undefined:bytes);
 }catch(e){res.writeHead(404);res.end();}});
 await new Promise(r=>server.listen(0,'127.0.0.1',r));return {server,origin:'http://127.0.0.1:'+server.address().port};
}
function pct(arr,p){const s=arr.slice().sort((a,b)=>a-b),i=Math.max(0,Math.ceil(p*s.length)-1);return s[i];}
function summary(arr){return {n:arr.length,p50Ms:pct(arr,.5),p95Ms:pct(arr,.95),minMs:Math.min(...arr),maxMs:Math.max(...arr)};}
const browser=await chromium.launch({executablePath:await sparticuz.executablePath(),args:sparticuz.args,headless:true});
async function run(optimized){
 const {server,origin}=await serve(optimized),context=await browser.newContext({viewport:{width:1500,height:900}}),page=await context.newPage();
 const pageErrors=[],externalRequests=[];page.on('pageerror',e=>pageErrors.push(e.message));page.on('request',r=>{if(!r.url().startsWith(origin+'/')&&!r.url().startsWith('blob:')&&!r.url().startsWith('data:'))externalRequests.push(r.url());});
 try{
  await page.goto(origin+'/R1_Batch5/editor/index.html',{waitUntil:'domcontentloaded'});
  await page.waitForFunction(()=>window.__HS!==undefined,null,{timeout:180000});assert(await page.evaluate(()=>__HS.ready),await page.evaluate(()=>JSON.stringify(__HS.error)));
  await page.waitForFunction(()=>!__HS.controller.getState().pending&&__HS.controller.getState().quality==='ready'&&__HS.viewport.stats().revision===__HS.controller.getState().revision,null,{timeout:90000});
  const loadMs=await page.evaluate(()=>__HS.loadMs);
  await page.getByTestId('parameter-search').fill('height');
  async function settled(){const t=performance.now();await page.waitForFunction(()=>!__HS.controller.getState().pending&&__HS.controller.getState().quality==='ready'&&__HS.viewport.stats().revision===__HS.controller.getState().revision,null,{timeout:90000});return performance.now()-t;}
  // Warm existing deformation and render resources before timing.
  await page.evaluate(()=>{__HS.controller.set('height',.15);});await settled();
  const edits=[],settles=[],undoRedo=[],domCounts=[],states=[];
  for(let repeat=0;repeat<3;repeat++){
   const r=await page.evaluate(async(rep)=>{
    const ctr=__HS.controller,slider=document.querySelector('[data-testid="slider-height"]');
    let mutations={body:0,inspector:0},obs=[];
    for(const [name,element] of [['body',document.querySelector('#body-panel')],['inspector',document.querySelector('#inspector')]]){
      const ob=new MutationObserver(rs=>{mutations[name]+=rs.length;});ob.observe(element,{subtree:true,childList:true,attributes:true,characterData:true});obs.push([name,ob]);
    }
    slider.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true}));
    const ms=[];
    for(let i=0;i<16;i++){
      const value=((i%2===0?1:-1)*(.18+i*.022)+(rep*.01)).toFixed(2);
      await new Promise(requestAnimationFrame);
      const t=performance.now();slider.value=value;slider.dispatchEvent(new Event('input',{bubbles:true}));ms.push(performance.now()-t);
    }
    const start=performance.now();slider.dispatchEvent(new Event('change',{bubbles:true}));const commitMs=performance.now()-start;
    for(const [name,ob] of obs){mutations[name]+=ob.takeRecords().length;ob.disconnect();}
    return {ms,commitMs,mutations,sliderValue:ctr.getState().sliders.height,revision:ctr.getState().revision};
   },repeat);
   edits.push(...r.ms);domCounts.push(r.mutations);states.push(r);settles.push(await settled());
   for(const type of ['undo','redo']){
    const latency=await page.evaluate(k=>{const t=performance.now();document.querySelector('[data-testid="'+k+'"]').click();return performance.now()-t;},type);
    undoRedo.push(latency);await settled();
   }
  }
  // Event clone audit, separated from timed run. Count only controller event clones.
  const cloneAudit=await page.evaluate(async()=>{
    const original=globalThis.structuredClone;let count=0,byteTotal=0,typeCounts={};
    const bytes=(v,seen=new WeakSet())=>{if(!v||typeof v!=='object'||seen.has(v))return 0;seen.add(v);if(ArrayBuffer.isView(v))return v.byteLength;if(v instanceof ArrayBuffer)return v.byteLength;if(v instanceof Map)return [...v.values()].reduce((n,x)=>n+bytes(x,seen),0);return Object.values(v).reduce((n,x)=>n+bytes(x,seen),0);};
    globalThis.structuredClone=function(v,...args){if(v?.type&&v?.state&&typeof v.revision==='number'){count++;typeCounts[v.type]=(typeCounts[v.type]??0)+1;byteTotal+=bytes(v);}return original(v,...args);};
    const c=__HS.controller,calls=[.2,-.3,.4,-.45,.52];
    c.beginDrag();for(const x of calls)c.set('height',x);c.endDrag();
    await c.waitForQuality();globalThis.structuredClone=original;
    return {eventClones:count,geometryBytesCopied:byteTotal,typeCounts};
  });
  await settled();
  // Repeat real built-in preset, JSON export/import, invalid rejection and unit solve checks.
  const behavior=await page.evaluate(async()=>{
   const c=__HS.controller;const checks=[];
   c.loadBuiltin('Tall_Narrow');let q=await c.waitForQuality();checks.push(['builtin',Math.abs(c.getState().sliders.height-.75)<1e-6]);const preset=await c.exportPreset();
   c.reset();await c.waitForQuality();c.loadPreset(preset);q=await c.waitForQuality();checks.push(['preset-roundtrip',Math.abs(c.getState().sliders.height-.75)<1e-6&&Math.abs(q.pose.measurements.height-preset.measured_si.height)<1e-12]);
   const before=JSON.stringify(c.getState().sliders);let rejected=false;try{c.set('height',2);}catch{rejected=true;}checks.push(['invalid-rollback',rejected&&JSON.stringify(c.getState().sliders)===before]);
   c.reset();const sol=await c.solveTargets({height:173},{unit:'cm'});checks.push(['measurement-solve',Math.abs(sol.measured.height-1.73)<=.0003+1e-8]);
   c.reset();await c.waitForQuality();
   // Listener mutation isolation on default API and metadata-only opted-in observers.
   let mutated=false,intact=false,filtered=false;
   const un1=c.subscribe(e=>{if(e.type==='preview'&&e.result){e.result.v[0]=99;e.state.sliders.height=99;mutated=true;}});
   const un2=c.subscribe(e=>{if(e.type==='preview'&&e.result){intact=e.result.v[0]!==99&&e.state.sliders.height!==99;}});
   const un3=c.subscribe(e=>{if(e.type==='state')filtered=!Object.hasOwn(e,'result')&&!Object.hasOwn(e,'pose');},{types:['state'],includeResult:false,includePose:false});
   c.set('height',.3);await c.waitForQuality();un1();un2();un3();
   checks.push(['listener-isolation',mutated&&intact&&c.getState().sliders.height!==99]);
   checks.push(['state-filter',filtered]);
   return {checks,finalState:c.getState().sliders,measuredHeight:c.getState().measurements.height,geometrySignature:c.getQuality().pose.topologySignature};
  });
  assert(behavior.checks.every(([,x])=>x),JSON.stringify(behavior));
  assert(!pageErrors.length&&!externalRequests.length,JSON.stringify({pageErrors,externalRequests}));
  return {condition:optimized?'editor-optimized-overrides-only':'baseline-unchanged',loadMs,edits:summary(edits),settles:summary(settles),undoRedo:summary(undoRedo),commit:summary(states.map(x=>x.commitMs)),domCounts,cloneAudit,behavior,pageErrors,externalRequests,raw:{edits,settles,undoRedo,states}};
 }finally{await context.close();await new Promise(r=>server.close(r));}
}
try{
 const baseline=await run(false);console.log('BASELINE',JSON.stringify({edits:baseline.edits,settles:baseline.settles,dom:baseline.domCounts,clones:baseline.cloneAudit}));
 const optimized=await run(true);console.log('OPTIMIZED',JSON.stringify({edits:optimized.edits,settles:optimized.settles,dom:optimized.domCounts,clones:optimized.cloneAudit}));
 const same=JSON.stringify(baseline.behavior.finalState)===JSON.stringify(optimized.behavior.finalState)&&baseline.behavior.measuredHeight===optimized.behavior.measuredHeight&&baseline.behavior.geometrySignature===optimized.behavior.geometrySignature;
 assert(same,'a/b behavior divergence');
 const report={status:'PASS',scope:'same actual baseline B3/B4 assets/runtime/renderer/app; only three B6 editor overrides; Chromium software-rendered loopback, no absolute performance guarantees',browser:browser.version(),baseline,optimized,behaviorParity:same};
 await fs.writeFile(path.join(out,'Editor_AB_Performance_Report.json'),JSON.stringify(report,null,2)+'\n');
} finally {await browser.close();}
