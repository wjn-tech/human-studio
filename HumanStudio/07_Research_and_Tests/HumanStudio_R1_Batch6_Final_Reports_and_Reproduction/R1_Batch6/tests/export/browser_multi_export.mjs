/** User-facing real editor export QA through actual portable checked launcher. */
import fs from 'node:fs/promises';import path from 'node:path';import {fileURLToPath,pathToFileURL} from 'node:url';import {createHash} from 'node:crypto';
const here=path.dirname(fileURLToPath(import.meta.url)),workspace=path.resolve(here,'../../..');
const root=path.resolve(process.argv[2]??path.join(workspace,'B6_Work')),out=path.resolve(process.argv[3]??path.join(here,'final'));
const browserDeps=path.resolve(process.env.B6_BROWSER_DEPS??path.join(workspace,'B6_browser/node_modules'));
const {default:chromium}=await import(pathToFileURL(path.join(browserDeps,'@sparticuz/chromium/build/index.js')));
const {chromium:pw}=await import(pathToFileURL(path.join(browserDeps,'playwright-core/index.mjs')));
await fs.mkdir(out,{recursive:true});
const launch=await import(pathToFileURL(path.join(root,'R1_Batch5/launch.mjs')));
const launcher=await launch.startLocalServer({root,port:0});
const url=launcher.url;
const browser=await pw.launch({executablePath:await chromium.executablePath(),args:chromium.args,headless:true});
const must=(x,m)=>{if(!x)throw Error(m)};
const sha=b=>createHash('sha256').update(b).digest('hex');
const result={schema:'HumanStudio.R1.B6.multi-export-browser/1',status:'RUNNING',packageRoot:root,actualPortableLauncher:true,browserVersion:browser.version(),verifiedInputSummary:launcher.inventory?.summary??{},scenarios:[],pageErrors:[],httpErrors:[]};
try{
 const page=await browser.newPage({acceptDownloads:true,viewport:{width:1440,height:1050}});
 page.on('pageerror',e=>result.pageErrors.push(String(e)));page.on('response',r=>{if(r.status()>=400)result.httpErrors.push({status:r.status(),url:new URL(r.url()).pathname});});
 page.on('console',e=>{if(e.type()==='error')console.log('CONSOLE:',e.text());});
 await page.goto(url);
 await page.waitForFunction(()=>window.__HS?.ready===true&&document.querySelector('#export')&&!document.querySelector('#export').disabled,null,{timeout:240000});
 const ready=()=>page.evaluate(async()=>{const c=window.__HS.controller;const q=await c.waitForQuality();const s=c.getState();if(q.revision!==s.revision)throw Error('stale QA');return {revision:s.revision,sliders:s.sliders,measurements:s.measurements,canUndo:s.canUndo,symmetryLocked:s.symmetryLocked};});
 async function slider(id,value){
   await page.getByTestId('parameter-search').fill(id);
   await page.getByTestId('slider-'+id).fill(String(value));
   await page.waitForFunction(({id,value})=>Math.abs((window.__HS.controller.getState().sliders[id]??0)-value)<1e-6,{id,value},{timeout:30000});
   return ready();
 }
 async function reset(){await page.getByTestId('reset-all').click();await page.waitForFunction(()=>Object.values(window.__HS.controller.getState().sliders).every(x=>x===0));return ready();}
 async function downloadScenario(name,part,state,description){
   await page.locator('#export').click();await page.locator('#export-dialog').waitFor({state:'visible'});
   const dp=page.waitForEvent('download',{timeout:120000});await page.locator('#export-'+part).click();
   const d=await dp;const browserFilename=d.suggestedFilename();must(browserFilename.endsWith('.glb'),'not a GLB download');
   const filename=name+'__'+browserFilename;const p=path.join(out,filename);await d.saveAs(p);must(!await d.failure(),'browser download failed');
   const st=await ready();must(st.revision===state.revision,'pose revision changed during export');
   for(const k of Object.keys(state.sliders))must(state.sliders[k]===st.sliders[k],'parameter changed during export '+k);
   const b=await fs.readFile(p),last=await page.evaluate(()=>{const x=window.__HS.getLastExport?.();return x?{revision:x.revision,sha256:x.sha256,byteLength:x.byteLength,part:x.part}:null;});
   must(last&&last.revision===state.revision&&last.sha256===sha(b)&&last.part===part,'browser export status does not match downloaded bytes');
   const row={name,part,description,revision:state.revision,parameters:state.sliders,measurements:state.measurements,symmetryLocked:state.symmetryLocked,filename,browserFilename,byteLength:b.length,sha256:sha(b),status:'PASS'};
   result.scenarios.push(row);console.log('Downloaded',name,part,state.revision,b.length,sha(b));
   await page.screenshot({path:path.join(out,name+'_export_dialog.png')});await page.locator('#export-close').click();return row;
 }
 const neutral=await ready();result.initialRevision=neutral.revision;
 // A legitimate inherited preset is applied with the actual selector.
 await page.getByTestId('preset-select').selectOption('Tall_Narrow');
 await page.waitForFunction(()=>Object.values(window.__HS.controller.getState().sliders).some(x=>x!==0),null,{timeout:30000});
 const a=await ready();must(a.revision>neutral.revision,'preset did not commit');
 await downloadScenario('preset_TallNarrow','body',a,'Original legal Tall_Narrow preset applied through inherited actual preset selector');
 // Independent left thumb and right fourth toe with symmetry unlocked.
 await reset();
 const sym=page.getByTestId('symmetry-toggle');if(await sym.isChecked())await sym.uncheck();
 await page.waitForFunction(()=>window.__HS.controller.getState().symmetryLocked===false);
 await slider('thumb_length_l',.35);
 await slider('toe_length_fourth_r',.35);
 const b=await slider('upper_arm_length',.2);
 must(Math.abs(b.sliders.thumb_length_l-.35)<1e-6&&Math.abs(b.sliders.toe_length_fourth_r-.35)<1e-6&&!b.symmetryLocked,'asymmetric edit not actually retained');
 await downloadScenario('asymmetric_digits','body',b,'Actual UI symmetry unlocked, left thumb +0.35, right fourth toe +0.35, upper arm +0.2');
 // Legal target solve plus independent undo from another active slider.
 await reset();
 await slider('height',.4);await slider('shoulder_width',-.25);
 await page.getByTestId('parameter-search').fill('height');await page.getByTestId('target-height').fill('173');await page.getByTestId('solve-height').click();
 await page.waitForFunction(()=>Math.abs((window.__HS.controller.getState().measurements?.height??0)*100-173)<.075,null,{timeout:120000});
 const solved=await ready();must(Math.abs(solved.measurements.height*100-173)<.075,'target solve not in tolerance');
 await slider('waist',.3);await page.getByTestId('undo').click();
 await page.waitForFunction(()=>Math.abs(window.__HS.controller.getState().sliders.waist??0)<1e-10,null,{timeout:30000});
 const c=await ready();must(Object.keys(solved.sliders).every(k=>solved.sliders[k]===c.sliders[k]),'undo failed to restore solved pose');
 result.solvedHeightCM=c.measurements.height*100;result.undoRestoredExact=true;
 await downloadScenario('solve_height_undo','body',c,'UI solve target 173cm after height/shoulder sliders, then waist temporary change and UI undo, exact restored solve');
 await downloadScenario('independent_V2','head',c,'Standalone V2 original source head, no current body head-offset/neck attachment');
 must(new Set(result.scenarios.filter(x=>x.part==='body').map(x=>x.sha256)).size===3,'body GLB outputs not distinct');
 result.status='PASS';
}catch(e){result.status='FAIL';result.error={message:e.message,stack:e.stack};throw e;}
finally{
 await fs.writeFile(path.join(out,'Browser_Multi_Export_Report.json'),JSON.stringify(result,null,2)+'\n');
 await browser.close();await new Promise(r=>launcher.server.close(r));
}
