import fs from 'node:fs/promises';import path from 'node:path';import os from 'node:os';import {pathToFileURL} from 'node:url';import assert from 'node:assert/strict';import chromium from '@sparticuz/chromium';import {chromium as pw} from 'playwright-core';
const root=path.resolve('..'),build=process.argv[2]??'B6_baseline',label=process.argv[3]??'baseline',app=path.join(root,build),out=path.join(root,'R1_Batch6/tests/performance');const loadStart=performance.now();
const {startLocalServer}=await import(pathToFileURL(path.join(app,'R1_Batch5/launch.mjs')).href);const srv=await startLocalServer({root:app,port:0}),serverStartMs=performance.now()-loadStart;
let report={label,status:'FAIL',hardware:{cpu:os.cpus()[0].model,logicalCpus:os.availableParallelism(),memBytes:os.totalmem(),platform:os.platform(),arch:os.arch(),node:process.version},serverStartMs,pageErrors:[],externalRequests:[]};
let browser;
try{
 browser=await pw.launch({executablePath:await chromium.executablePath(),args:chromium.args,headless:true});
 const page=await browser.newPage({viewport:{width:1440,height:840},acceptDownloads:true});
 page.on('pageerror',e=>report.pageErrors.push(String(e)));page.on('request',r=>{if(!r.url().startsWith(new URL(srv.url).origin)&&!r.url().startsWith('blob:')&&!r.url().startsWith('data:'))report.externalRequests.push(r.url());});
 let t0=performance.now();await page.goto(srv.url,{waitUntil:'domcontentloaded'});await page.waitForFunction(()=>window.__HS!==undefined,null,{timeout:180000});const info=await page.evaluate(()=>({ready:__HS.ready,error:__HS.error,loadMs:__HS.loadMs}));assert(info.ready,JSON.stringify(info));report.pageWallLoadMs=performance.now()-t0;report.appLoadMs=info.loadMs;
 const results=await page.evaluate(async()=>{
  const c=__HS.controller,v=__HS.viewport,model=__HS.assembly.bodyRuntime;const st=()=>c.getState();
  const percentile=(a,p)=>a.slice().sort((x,y)=>x-y)[Math.floor((a.length-1)*p)]??0;
  const summary=a=>({n:a.length,medianMs:percentile(a,.5),p95Ms:percentile(a,.95),maxMs:Math.max(...a)});
  const sync=async()=>{let q=await c.waitForQuality();await new Promise(r=>requestAnimationFrame(r));return q;};await sync();
  const perf={userAgent:navigator.userAgent,startHeap:performance.memory?.usedJSHeapSize??null,webGL2:v.stats().webGL2,bodyStats:v.stats().body};
  // Same deterministic uncached parameters, direct native geometry and complete final evaluate.
  let a=[],b=[],d=[];for(let i=0;i<36;i++){const p={height:.45*Math.sin(.19*i+.04),waist:.24*Math.cos(.11*i),shoulder_width:.22*Math.sin(.13*i),thumb_length_l:.15*Math.cos(.21*i)};model.clearCache();let t=performance.now();model.deform(p);a.push(performance.now()-t);model.clearCache();t=performance.now();model.evaluate(p,{normals:true,nails:true,measurements:true});b.push(performance.now()-t);let f=model.evaluate(p,{normals:true,nails:true});t=performance.now();v.update(f,{revision:st().revision});d.push(performance.now()-t);}
  perf.nativeGeometry=summary(a);perf.nativeGeometryNormalsNailsMeasures=summary(b);perf.viewportAttributeUpdate=summary(d);
  // Actual UI controller event path and displayed state; settle after every edit for 12 inputs.
  // Reset viewport revision via fresh page state or monotonic app updates: direct updates above increment internal revision, thus use monotonically newer controller requests and only compare actual controller quality.
  let edits=[],settled=[];c.setSymmetry(false);await c.waitForQuality();
  for(let i=0;i<12;i++){let p=.27*Math.sin(.3*i+.04),t=performance.now();c.set('height',p);edits.push(performance.now()-t);await c.waitForQuality();settled.push(performance.now()-t);}
  perf.controllerEdit=summary(edits);perf.controllerEditToExact=summary(settled);
  // 60 native controller inputs through a single pointer-drag transaction (coalesced final quality).
  let drag=[],start=performance.now();c.beginDrag();for(let i=0;i<60;i++){let t=performance.now();c.set('waist',.3*Math.sin(i*.12));drag.push(performance.now()-t);}c.endDrag();await c.waitForQuality();perf.continuous60Inputs={...summary(drag),wallMs:performance.now()-start,latestExact:c.getQuality()?.revision===st().revision};
  // Cache fetch performance and exact neutral recovery.
  model.clearCache();model.deform({height:.345});let cache=[];for(let i=0;i<100;i++){let t=performance.now();model.deform({height:.345});cache.push(performance.now()-t);}perf.cache=summary(cache);perf.cacheStats=model.cacheStats();
  c.reset();await c.waitForQuality();const q=c.getQuality(),base=model.canonical();perf.neutralExact=q.pose.v.every((x,i)=>x===base.v[i])&&q.pose.cornerNormals.every((x,i)=>x===base.cornerNormals[i]);
  // Actual render submission loop (not display FPS or hardware GPU driver timing).
  const frames=[];let t=performance.now();for(let i=0;i<30;i++){await new Promise(r=>requestAnimationFrame(r));const t0=performance.now();v.renderNow();frames.push(performance.now()-t0);}perf.forcedFrameSubmission={...summary(frames),wallMs:performance.now()-t,submittedFramesPerSecond:30*1000/(performance.now()-t),scope:'software WebGL2 direct render calls, not hardware GPU/frame rate'};
  t=performance.now();await v.setMode('realistic');perf.bodyTextureLoadMs=performance.now()-t;perf.skinMapCount=v.stats().realisticStatus?.mapCount;perf.skinTiles=v.stats().realisticStatus?.tiles;perf.endHeap=performance.memory?.usedJSHeapSize??null;perf.gpuVRAM='not available in this headless SwiftShader environment';perf.passed=perf.neutralExact&&perf.continuous60Inputs.latestExact&&perf.skinMapCount===22&&v.stats().revision===st().revision;
  await v.setMode('gray');return perf;
 });
 report.browser=browser.version();report.perf=results;report.status=results.passed&&!report.pageErrors.length&&!report.externalRequests.length?'PASS':'FAIL';
}catch(e){report.error=String(e);report.stack=e.stack;console.log(e.stack);}finally{if(browser)await browser.close();srv.server.close();await fs.writeFile(path.join(out,label+'.json'),JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report,null,2));if(report.status!=='PASS')process.exitCode=1;}
