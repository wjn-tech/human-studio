import {createRequire} from 'node:module';
import {fileURLToPath,pathToFileURL} from 'node:url';
import path from 'node:path';
import fs from 'node:fs/promises';
import http from 'node:http';
const require=createRequire(new URL('../../../B6_browser/package.json',import.meta.url)), chromium=(await import(pathToFileURL(require.resolve('@sparticuz/chromium')))).default,{chromium:pw}=require('playwright-core');
const root=fileURLToPath(new URL('../../../',import.meta.url)),out=fileURLToPath(new URL('./',import.meta.url));
const mime={'.html':'text/html; charset=utf-8','.mjs':'application/javascript','.js':'application/javascript','.json':'application/json','.css':'text/css','.png':'image/png'};
const server=http.createServer(async(req,res)=>{try{
 const u=new URL(req.url,'http://127.0.0.1');
 if(u.pathname==='/qa.html'){
   const v=u.searchParams.get('variant')??'baseline';if(!['baseline','work'].includes(v))throw Error('variant');
   res.writeHead(200,{'Content-Type':mime['.html']});res.end(`<!doctype html><meta charset="utf-8"><script type="importmap">{"imports":{"three":"/${v}/R1_Batch4/node_modules/three/build/three.module.js","three/addons/":"/${v}/R1_Batch4/node_modules/three/examples/jsm/"}}</script><style>html,body{margin:0;overflow:hidden}#view{width:100vw;height:100vh}canvas{width:100%;height:100%;display:block}</style><div id="view"></div><script type="module" src="/fixture.mjs"></script>`);return;
 }
 if(u.pathname==='/fixture.mjs'){res.writeHead(200,{'Content-Type':mime['.mjs']});res.end(await fs.readFile(path.join(out,'browser_fixture.mjs')));return;}
 const [variant,...segments]=decodeURIComponent(u.pathname).slice(1).split('/');
 const prefix=variant==='baseline'?'B6_baseline':variant==='work'?'B6_Work':null;
 if(!prefix||segments.some(x=>x==='..'||x==='.')||!['R1_Batch3','R1_Batch4','R1_Batch5','R1_input'].includes(segments[0]))throw Error('path');
 const f=path.resolve(root,prefix,...segments);if(!f.startsWith(path.join(root,prefix)+path.sep))throw Error('path');
 const b=await fs.readFile(f);res.writeHead(200,{'Content-Type':mime[path.extname(f)]??'application/octet-stream','Cache-Control':'no-store'});res.end(b);
 }catch{res.writeHead(404);res.end();}});
await new Promise(r=>server.listen(0,'127.0.0.1',r));const origin='http://127.0.0.1:'+server.address().port;
let browser;
try{
 browser=await pw.launch({executablePath:await chromium.executablePath(),args:[...chromium.args,'--enable-unsafe-swiftshader'],headless:true});
 const reports={};
 for(const variant of ['baseline','work']){
   const page=await browser.newPage({viewport:{width:920,height:680},deviceScaleFactor:1}),pageErrors=[],consoleErrors=[],external=[];
   page.on('pageerror',e=>pageErrors.push(String(e)));page.on('console',m=>{if(m.type()==='error')consoleErrors.push(m.text());});
   await page.route('**/*',r=>{if(!r.request().url().startsWith(origin+'/')){external.push(r.request().url());return r.abort();}return r.continue();});
   await page.goto(origin+'/qa.html?variant='+variant);await page.waitForFunction(()=>window.viewportBench,null,{timeout:180000});
   const result=await page.evaluate(()=>window.viewportBench);result.pageErrors=pageErrors;result.consoleErrors=consoleErrors;result.externalRequests=external;
   if(pageErrors.length||consoleErrors.length||external.length)result.status='FAIL';
   reports[variant]=result;console.log(variant,result.status,result.error??'',result.timing?.final?.updateMs);await page.close();
 }
 const exact=JSON.stringify(reports.baseline.hashes)===JSON.stringify(reports.work.hashes);
 const report={status:exact&&Object.values(reports).every(x=>x.status==='PASS')?'PASS':'FAIL',browser:browser.version(),pixelExact:exact,sameFrameCount:Object.keys(reports.baseline.hashes??{}).length,reports};
 await fs.writeFile(path.join(out,'Browser_Viewport_Performance_Parity.json'),JSON.stringify(report,null,2)+'\n');
 console.log(JSON.stringify({status:report.status,pixelExact:exact,frameCount:report.sameFrameCount,baseline:reports.baseline.timing,work:reports.work.timing},null,2));
 if(report.status!=='PASS')process.exitCode=1;
}finally{await browser?.close();server.closeAllConnections();await new Promise(r=>server.close(r));}
