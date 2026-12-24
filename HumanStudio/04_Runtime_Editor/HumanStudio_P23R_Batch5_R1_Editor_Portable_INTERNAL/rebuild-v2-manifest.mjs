/** Rebuild copied internal portable package manifest after approved V2 integration.
 * Baseline archived manifest remains unchanged. No external requests.
 */
import fs from 'node:fs/promises';
import path from 'node:path';
import {createHash} from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {buildRoutes} from './R1_Batch5/launch.mjs';
const root=path.dirname(fileURLToPath(import.meta.url));
const hash=b=>createHash('sha256').update(b).digest('hex');
const output=path.join(root,'PORTABLE_FILE_MANIFEST.json');
try{await fs.unlink(output);}catch(e){if(e.code!=='ENOENT')throw e;}
const r=await buildRoutes(root);const files=[];
async function walk(dir){
 for(const e of await fs.readdir(dir,{withFileTypes:true})){
  const p=path.join(dir,e.name),rel=path.relative(root,p).split(path.sep).join('/');
  if(e.isSymbolicLink())throw Error('Symlink forbidden '+rel);
  if(e.isDirectory())await walk(p);
  else if(e.isFile()&&rel!=='PORTABLE_FILE_MANIFEST.json'){
   const b=await fs.readFile(p);files.push({path:rel,bytes:b.length,sha256:hash(b)});
  }
 }
}
await walk(root);files.sort((a,b)=>a.path.localeCompare(b.path));
const old=await fs.readFile(path.join(root,'PORTABLE_FILE_MANIFEST_R1_B6_ARCHIVE.json'));
const manifest={format:'humanstudio.p23r-b5.local-package/1',policy:'private local internal-only; actual V2 static components; no external services or commercial claim',sourceAssets:r.summary.sourceAssets,sourceFiles:r.summary.sourceFiles,v2Assets:r.summary.v2Assets,v2Files:r.summary.v2Files,allowedRoutes:r.routes.size,sourceManifests:r.summary.manifests,totalFiles:files.length,totalBytes:files.reduce((s,f)=>s+f.bytes,0),previousPortableManifestSHA256:hash(old),files};
await fs.writeFile(output,JSON.stringify(manifest,null,2)+'\n');console.log(JSON.stringify({created:true,totalFiles:files.length,totalBytes:manifest.totalBytes,...r.summary},null,2));
