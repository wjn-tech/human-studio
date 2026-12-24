import assert from 'node:assert/strict';
import http from 'node:http';
import fs from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import {createHash} from 'node:crypto';
import {startLocalServer,regularFile,checkedRead,ENTRY,DEFAULT_ROOT} from '../launch.mjs';
const sha=b=>createHash('sha256').update(b).digest('hex');
const app=await startLocalServer({port:0});
const port=app.server.address().port;
const results=[];
function req(target,{method='GET',headers={}}={}){
 return new Promise((resolve,reject)=>{const r=http.request({hostname:'127.0.0.1',port,path:target,method,headers},res=>{const data=[];res.on('data',x=>data.push(x));res.on('end',()=>resolve({status:res.statusCode,headers:res.headers,body:Buffer.concat(data)}));});r.on('error',reject);r.end();});
}
async function verify(target,expected,options={}){
 const r=await req(target,options);assert.equal(r.status,expected,target);results.push({target,status:r.status,method:options.method??'GET'});return r;
}
try{
 assert.equal(app.server.address().address,'127.0.0.1');
 const entry=await verify(ENTRY,200);
 assert.match(entry.headers['content-type'],/^text\/html/);
 assert.match(entry.headers['content-security-policy'],/connect-src 'self'/);
 assert.equal(entry.headers['cross-origin-resource-policy'],'same-origin');
 assert.equal(entry.headers['cache-control'],'no-store');
 assert.equal(entry.headers['access-control-allow-origin'],undefined);
 assert.equal(sha(entry.body),app.inventory.routes.get(ENTRY).sha256);
 const r=await verify('/',302);assert.equal(r.headers.location,ENTRY);
 await verify('/R1_Batch5/editor/',302);
 await verify('/R1_Batch5/editor/notfound.js',404);
 await verify('/R1_input/HumanStudio_R1/assets/bundle/manifest.json',200);
 const bytes=await verify('/R1_input/HumanStudio_R1/assets/bundle/body/mesh/positions.f32',200);
 assert.equal(sha(bytes.body),'93b72862dc98eed234e5a919ea09c6aee0fe403e39e024a88152362638a29438');
 const head=await verify('/R1_input/HumanStudio_R1/assets/bundle/body/mesh/positions.f32',200,{method:'HEAD'});assert.equal(head.body.length,0);assert.equal(Number(head.headers['content-length']),523704);
 const m=await verify('/R1_Batch3/runtime/body-runtime.mjs',200);assert.match(m.headers['content-type'],/javascript/);
 await verify('/R1_Batch4/node_modules/three/build/three.module.js',200);
 await verify('/R1_Batch4/node_modules/three/examples/jsm/controls/OrbitControls.js',200);
 await verify('/R1_Batch4/node_modules/three/examples/jsm/exporters/GLTFExporter.js',200);
 await verify('/R1_Batch4/node_modules/three/examples/jsm/libs/draco/draco_decoder.js',404);
 await verify('/R1_Batch3/reference/fixtures.json',404);
 await verify('/R1_input/HumanStudio_R1/README.md',404);
 await verify('/R1_input/HumanStudio_R1/assets/bundle/',403);
 await verify('/R1_Batch5/tests/launch.test.mjs',404);
 for(const p of ['/../etc/passwd','/%2e%2e/etc/passwd','/R1_Batch5/editor/%252e%252e/launch.mjs','/R1_Batch5/editor/%5c..%5c..','//example.org/','/abc%00','/bad%zz','/R1_Batch5/editor/index.html?external=1'])await verify(p,403);
 await verify(ENTRY,405,{method:'POST'});
 await verify(ENTRY,403,{headers:{Host:'example.org:'+port}});
 await verify(ENTRY,403,{headers:{'Sec-Fetch-Site':'cross-site'}});
 const tmp=await fs.mkdtemp(path.join(DEFAULT_ROOT,'R1_Batch5/tests/launcher-symlink-fixture-'));
 try{
  await fs.writeFile(path.join(tmp,'safe'),'hello');
  await fs.symlink(path.join(tmp,'safe'),path.join(tmp,'alias'));
  await assert.rejects(regularFile(tmp,'alias'),/Symlink/);
  await assert.rejects(checkedRead(tmp,'safe',{expectedSHA:'0'.repeat(64)}),/SHA256 mismatch/);
  await assert.rejects(checkedRead(tmp,'safe',{expectedBytes:4}),/byte count mismatch/);
  results.push({check:'symlink rejected, changed/hash byte count rejected',pass:true});
 }finally{await fs.rm(tmp,{recursive:true,force:true});}
 console.log(JSON.stringify({passed:true,loopback:app.server.address().address,externalNetwork:false,sourceAssets:app.inventory.summary.sourceAssets,sourceFiles:app.inventory.summary.sourceFiles,allowedRoutes:app.inventory.summary.routes,requests:results},null,2));
}finally{app.server.close();}
