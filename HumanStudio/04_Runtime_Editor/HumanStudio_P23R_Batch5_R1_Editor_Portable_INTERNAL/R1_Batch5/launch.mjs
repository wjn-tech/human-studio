/**
 * Human Studio R1 Batch 6 internal optimized private, read-only loopback server.
 * No CDN, npm install, proxy, upload, telemetry, remote bindings or directory listing.
 * Exact route set derived from frozen manifests and minimal code allowlists.
 */
import http from 'node:http';
import fs from 'node:fs/promises';
import { constants } from 'node:fs';
import path from 'node:path';
import { createHash } from 'node:crypto';
import { spawn } from 'node:child_process';
import { fileURLToPath, pathToFileURL } from 'node:url';

const THIS=path.dirname(fileURLToPath(import.meta.url));
export const DEFAULT_ROOT=path.dirname(THIS);
const sha=b=>createHash('sha256').update(b).digest('hex');
export const ENTRY='/R1_Batch5/editor/index.html';
const B1='R1_input/HumanStudio_R1/assets/bundle';
const B3='R1_Batch3';
const B4='R1_Batch4';
const B5='R1_Batch5';
const V2='V2_assets/v2_bundle';
const FROZEN_MANIFESTS=Object.freeze({
 'V2_assets/v2_bundle/manifest.json':'839ce55c8a7c29b76125790bbe8295bde53e671e51290bae02a09f42df96765b',
 'R1_input/HumanStudio_R1/assets/bundle/manifest.json':'b584a1f36b50c813e6c274a60db469bcd44321d308534f370129c31dc5f88db6',
 'R1_Batch3/Runtime_Asset_Manifest.json':'ce1fb93a54d32efc3d8bf035b2b4ad5acb532ecee6b75b6ceed1a28a5889f72a',
 'R1_Batch4/Batch4_Package_Manifest.json':'2bb0bf4adbaecb46978bd78f4ec8cbf3059c0a8c57e29c8dbbe5a491d8d0f5ac',
 'R1_Batch4/package-lock.json':'895cc82aa54a3d44a3d467debccdc553e4fc883427fc3de709a34ab387a9fa77',
});
const B1_HASH='19530a0d344c54e5a2d3249359cc61af81d281cdf47e0877697cef84d3375bb5'; // archive hash provenance
const relativeSafe=s=>typeof s==='string'&&s.length>0&&!/[\\%?#:\u0000-\u001f\u007f]/.test(s)&&!s.startsWith('/')&&s.split('/').every(p=>p!==''&&p!=='.'&&p!=='..');
const isApprovedB3=p=>p.startsWith('runtime/')&&/\.(?:mjs|js|bin|json|f64|f32|u32|u8)$/.test(p)&&!p.endsWith('/node-body-runtime.mjs')||p.startsWith('assets/body/')||p==='reference/upstream_humanoit/morph.js'||p==='reference/upstream_humanoit/LICENSE';
const isApprovedB4=p=>
 ['assembly/character-assembly.mjs','assembly/component-catalog.mjs','assembly/neck.mjs','assembly/r1-loader/asset-loader.mjs',
 'adapters/future/contract.mjs','adapters/future/registry.mjs','adapters/future/Future_Capability_Registry.json',
 'adapters/humanoit/render/index.mjs','adapters/humanoit/render/Source_Provenance.json',
 'adapters/humanoit/export/static-export.mjs','adapters/humanoit/export/upstream/export-geometry.mjs','adapters/humanoit/export/upstream/Provenance.json','adapters/humanoit/export/upstream/LICENSE',
 'adapters/humanoit/render/upstream/LICENSE','adapters/humanoit/render/upstream/src/math/mesh.js',
 ...['wire','rig-light','close-light','softbox','key-flag'].map(n=>'adapters/humanoit/render/upstream/src/studio/'+n+'.js')].includes(p);
const THREE_FILES=Object.freeze({
 'build/three.module.js':'1bb0b770bac5da2b59b21aa5fff4c547eeb864d4e408e4c36fbc6ced1dce0e9e',
 'build/three.core.js':'03fb6e9fa08628385a9096948593251ae473239c7039496d7c280cba73d84631',
 'examples/jsm/exporters/GLTFExporter.js':'19eaecd4ba14c84060a54ee418d24389dc484b0e3acacaa390640e9698eefb0e',
 'examples/jsm/controls/OrbitControls.js':'e1cdf5833c6e0aa095bd1a4f67dffe68f35677a992e1fb26fe374b5b759ce267',
 'LICENSE':'bfe119ea4fd413f5f7ca3fcd63adb0c4a073ed39daa2fe7d3e6b769e21272601',
 'package.json':'4333673f9eedf7a62072f781a8eae5ac673a160fbe253ca1a3d08238469f7145'
});
const STATIC_HEADERS={
 'X-Content-Type-Options':'nosniff','X-Frame-Options':'DENY','Referrer-Policy':'no-referrer','Cache-Control':'no-store',
 'Cross-Origin-Resource-Policy':'same-origin','Cross-Origin-Opener-Policy':'same-origin',
 'Content-Security-Policy':"default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; connect-src 'self'; img-src 'self' blob: data:; worker-src 'self' blob:; object-src 'none'; frame-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"
};
const type=p=>({'.html':'text/html; charset=utf-8','.js':'text/javascript; charset=utf-8','.mjs':'text/javascript; charset=utf-8','.css':'text/css; charset=utf-8','.json':'application/json; charset=utf-8','.svg':'image/svg+xml','.png':'image/png','.jpg':'image/jpeg','.jpeg':'image/jpeg','.webp':'image/webp','.txt':'text/plain; charset=utf-8','.glb':'model/gltf-binary'}[path.extname(p).toLowerCase()]??'application/octet-stream');
export async function regularFile(root,rel){
 if(!relativeSafe(rel))throw Error('Unsafe relative path');
 let cursor=root;
 for(const seg of rel.split('/')){
  cursor=path.join(cursor,seg);
  const st=await fs.lstat(cursor);
  if(st.isSymbolicLink())throw Error('Symlink denied');
  if(cursor!==path.join(root,rel)&&!st.isDirectory())throw Error('Invalid directory');
 }
 const final=await fs.realpath(cursor);
 const relative=path.relative(root,final);
 if(relative.startsWith('..'+path.sep)||relative==='..'||path.isAbsolute(relative)||!relative)throw Error('Real path outside package root');
 const st=await fs.lstat(cursor);
 if(!st.isFile())throw Error('Not a regular file');
 return {file:cursor,stat:st};
}
export async function checkedRead(root,rel,{expectedBytes,expectedSHA}={}){
 const {file,stat}=await regularFile(root,rel);
 // Open without following final symlink on platforms that support O_NOFOLLOW.
 const h=await fs.open(file,constants.O_RDONLY|(constants.O_NOFOLLOW??0));
 try {
  const before=await h.stat();
  if(!before.isFile()||before.dev!==stat.dev||before.ino!==stat.ino||before.size!==stat.size)throw Error('File changed while opening');
  const out=await h.readFile();
  if(expectedBytes!==undefined&&out.length!==expectedBytes)throw Error('File byte count mismatch: '+rel);
  if(expectedSHA!==undefined&&sha(out)!==expectedSHA)throw Error('File SHA256 mismatch: '+rel);
  return out;
 }finally{await h.close();}
}
async function walkEditor(root,rel,out){
 const {dir}=await (async()=>{
  if(!relativeSafe(rel))throw Error('Unsafe editor directory');
  let cursor=root;for(const p of rel.split('/')){cursor=path.join(cursor,p);const st=await fs.lstat(cursor);if(st.isSymbolicLink()||!st.isDirectory())throw Error('Invalid editor directory');}
  return {dir:cursor};
 })();
 for(const ent of await fs.readdir(dir,{withFileTypes:true})){
  const name=rel+'/'+ent.name;
  if(!relativeSafe(name)||ent.name.startsWith('.'))continue;
  if(ent.isSymbolicLink())throw Error('Symlink in editor: '+name);
  if(ent.isDirectory())await walkEditor(root,name,out);
  else if(ent.isFile()&&/\.(?:html|mjs|js|css|json|png|jpe?g|svg|webp|woff2)$/.test(ent.name))out.push(name);
 }
}
function requireHashRecord(f){
 if(!relativeSafe(f.path)||!Number.isSafeInteger(f.bytes)||f.bytes<0||typeof f.sha256!=='string'||!/^[0-9a-f]{64}$/.test(f.sha256))throw Error('Invalid manifest record');
}
export async function buildRoutes(root=DEFAULT_ROOT,{verifyAll=true}={}){
 root=await fs.realpath(root);
 const routes=new Map(), packagePaths=new Map(), manifests={};
 async function add(rel,expected){
  if(routes.has('/'+rel))return;
  const b=await checkedRead(root,rel,{expectedSHA:expected?.sha256,expectedBytes:expected?.bytes});
  const row={path:rel,bytes:b.length,sha256:sha(b)};
  routes.set('/'+rel,row);packagePaths.set(rel,row);
 }
 async function metadata(rel){
  const b=await checkedRead(root,rel,{expectedSHA:FROZEN_MANIFESTS[rel]});packagePaths.set(rel,{path:rel,bytes:b.length,sha256:sha(b)});
  manifests[rel]=sha(b);
  return JSON.parse(b);
 }
 const b1=await metadata(B1+'/manifest.json');
 if(b1.assets.length!==45||b1.release?.status==='production')throw Error('Unexpected canonical bundle');
 const sourceFiles=new Map();
 for(const a of b1.assets){
  if(a.license?.distributionPolicy!=='internal-only'&&a.license?.status!=='internal-only'&&a.status!=='interface-only')throw Error('Unexpected asset license scope: '+a.id);
  for(const f of a.files){requireHashRecord(f);if(sourceFiles.has(f.path)&&sourceFiles.get(f.path).sha256!==f.sha256)throw Error('Conflicting asset manifest path');sourceFiles.set(f.path,f);}
 }
 await add(B1+'/manifest.json');
 for(const f of sourceFiles.values())await add(B1+'/'+f.path,f);
 const v2=await metadata(V2+'/manifest.json');
 if(v2.assets.length!==27||v2.release?.status==='production')throw Error('Unexpected V2 additive asset bundle');
 const v2files=new Map();
 for(const a of v2.assets){
  if(a.license?.distributionPolicy!=='internal-only'&&a.license?.status!=='internal-only'&&a.status!=='interface-only')throw Error('Unexpected V2 asset license scope '+a.id);
  for(const f of a.files){requireHashRecord(f);if(v2files.has(f.path)&&v2files.get(f.path).sha256!==f.sha256)throw Error('Conflicting V2 path');v2files.set(f.path,f);}
 }
 await add(V2+'/manifest.json');
 for(const f of v2files.values())await add(V2+'/'+f.path,f);
 
 const b3=await metadata(B3+'/Runtime_Asset_Manifest.json');
 if(b3.sourceBundleSHA256!==B1_HASH||b3.status!=='internal-only')throw Error('B3 source release mismatch');
 for(const f of b3.files){requireHashRecord(f);if(isApprovedB3(f.path))await add(B3+'/'+f.path,f);}
 const b4=await metadata(B4+'/Batch4_Package_Manifest.json');
 for(const f of b4.files){requireHashRecord(f);if(isApprovedB4(f.path))await add(B4+'/'+f.path,f);}
 // Lock integrity and exact install version; no third-party acquisition or arbitrary npm closure.
 const lock=await metadata(B4+'/package-lock.json'),pkg=await metadata(B4+'/node_modules/three/package.json');
 if(lock.packages?.['node_modules/three']?.version!=='0.181.2'||lock.packages['node_modules/three'].integrity!=='sha512-k/CjiZ80bYss6Qs7/ex1TBlPD11whT9oKfT8oTGiHa34W4JRd1NiH/Tr1DbHWQ2/vMUypxksLnF2CfmlmM5XFQ=='||pkg.version!=='0.181.2'||pkg.license!=='MIT')throw Error('Unexpected Three build/license');
 for(const [rel,sum] of Object.entries(THREE_FILES))await add(B4+'/node_modules/three/'+rel,{sha256:sum});
 let editor=[];await walkEditor(root,B5+'/editor',editor);
 for(const rel of editor)await add(rel);
 if(!routes.has(ENTRY))throw Error('Editor index missing');
 // Optional portable manifest records copied bytes, including non-served notices/start files.
 let portable=null;
 try{portable=await checkedRead(root,'PORTABLE_FILE_MANIFEST.json');}catch(e){if(e.code!=='ENOENT')throw e;}
 if(portable!==null){
  const full=JSON.parse(portable);
  if(full.format!=='humanstudio.p23r-b5.local-package/1')throw Error('Wrong portable package format');
  const list=new Map(full.files.map(f=>{requireHashRecord(f);return [f.path,f];}));
  for(const [rel,row] of packagePaths){
   const z=list.get(rel);if(!z||z.sha256!==row.sha256||z.bytes!==row.bytes)throw Error('Portable manifest record mismatch: '+rel);
  }
  if(verifyAll)for(const f of list.values())await checkedRead(root,f.path,{expectedSHA:f.sha256,expectedBytes:f.bytes});
 }
 return {root,routes,packagePaths,summary:{sourceAssets:b1.assets.length,sourceFiles:sourceFiles.size,v2Assets:v2.assets.length,v2Files:v2files.size,routes:routes.size,totalRouteBytes:[...routes.values()].reduce((n,x)=>n+x.bytes,0),manifests}};
}
export async function startLocalServer({root=DEFAULT_ROOT,port=5849}={}){
 if(!Number.isInteger(port)||port<0||port>65535)throw Error('Invalid port');
 const inventory=await buildRoutes(root);
 const {routes}=inventory;
 const server=http.createServer(async(req,res)=>{
  const finish=(code,message,headers={})=>{res.writeHead(code,{...STATIC_HEADERS,'Content-Type':'text/plain; charset=utf-8',...headers});res.end(req.method==='HEAD'?undefined:message+'\n');};
  try{
   if(req.socket.remoteAddress!=='127.0.0.1'&&req.socket.remoteAddress!=='::ffff:127.0.0.1')return finish(403,'Loopback clients only');
   const n=server.address().port;
   if(req.headers.host!==('127.0.0.1:'+n)&&req.headers.host!==('localhost:'+n))return finish(403,'Invalid local Host');
   if(req.headers['sec-fetch-site']==='cross-site')return finish(403,'Cross-site access denied');
   if(req.method!=='GET'&&req.method!=='HEAD')return finish(405,'Read-only server',{'Allow':'GET, HEAD'});
   const raw=req.url;
   if(typeof raw!=='string'||!raw.startsWith('/')||raw.startsWith('//')||raw.includes('?')||raw.includes('#'))return finish(403,'Unsafe request target');
   let decoded;
   try{decoded=decodeURIComponent(raw);}catch{return finish(403,'Unsafe path encoding');}
   if(decoded==='/'||decoded==='/R1_Batch5/editor/'){
    res.writeHead(302,{...STATIC_HEADERS,'Location':ENTRY});return res.end();
   }
   if(!relativeSafe(decoded.slice(1))||decoded.includes('\\'))return finish(403,'Unsafe path');
   const row=routes.get(decoded);
   if(!row)return finish(404,'Not an allowed editor asset');
   let b;
   try{b=await checkedRead(inventory.root,row.path,{expectedSHA:row.sha256,expectedBytes:row.bytes});}
   catch{return finish(403,'Asset integrity or file safety check failed');}
   res.writeHead(200,{...STATIC_HEADERS,'Content-Type':type(row.path),'Content-Length':b.length});
   res.end(req.method==='HEAD'?undefined:b);
  }catch{return finish(500,'Local asset service error');}
 });
 server.requestTimeout=30_000;server.headersTimeout=10_000;
 await new Promise((resolve,reject)=>{server.once('error',reject);server.listen(port,'127.0.0.1',resolve);});
 const url='http://127.0.0.1:'+server.address().port+ENTRY;
 return {server,url,inventory};
}
if(process.argv[1]&&pathToFileURL(path.resolve(process.argv[1])).href===import.meta.url){
 const args=process.argv.slice(2);
 try{
  if(args.some(a=>a!=='--verify'&&a!=='--open'&&!/^--port=\d+$/.test(a)))throw Error('Usage: node R1_Batch5/launch.mjs [--port=5849] [--verify] [--open]');
  if(args.includes('--verify')){const a=await buildRoutes();console.log(JSON.stringify({verified:true, ...a.summary},null,2));}
  else{
   const portArg=args.find(a=>a.startsWith('--port='));
   const s=await startLocalServer({port:portArg?Number(portArg.slice(7)):5849});
   console.log('Human Studio P2.3R Batch5 V2 local internal editor\n'+s.url+'\n(Loopback only. No external connection; close terminal to stop.)');
   if(args.includes('--open')){
    const open=process.platform==='win32'?['cmd.exe',['/d','/c','start','',s.url]]:process.platform==='darwin'?['open',[s.url]]:['xdg-open',[s.url]];
    const child=spawn(open[0],open[1],{detached:true,stdio:'ignore',windowsHide:true});
    child.on('error',()=>console.error('Open the local URL manually in your browser: '+s.url));
    child.unref();
   }
  }
 }catch(e){console.error('Human Studio refused to launch: '+e.message);process.exitCode=1;}
}
