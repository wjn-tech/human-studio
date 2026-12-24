/** Reproducible private package builder. Copies exact approved inputs to a new directory. */
import fs from 'node:fs/promises';
import path from 'node:path';
import {createHash} from 'node:crypto';
import {buildRoutes,checkedRead,DEFAULT_ROOT} from './launch.mjs';
const sha=b=>createHash('sha256').update(b).digest('hex');
const outputArg=process.argv[2];
if(!outputArg){console.error('Usage: node R1_Batch5/package-portable.mjs NEW_OUTPUT_DIRECTORY');process.exit(2);}
const destination=path.resolve(outputArg),root=await fs.realpath(DEFAULT_ROOT);
if(destination===root||destination.startsWith(path.join(root,'R1_input')+path.sep)||destination.startsWith(path.join(root,'R1_Batch3')+path.sep)||destination.startsWith(path.join(root,'R1_Batch4')+path.sep)||destination.startsWith(path.join(root,'R1_Batch5')+path.sep))throw Error('Output must be a new isolated directory, not inside any source tree');
await fs.mkdir(destination,{recursive:false});
const inventory=await buildRoutes(root);
const selected=new Map(inventory.packagePaths);
const notices=[
 'R1_input/HumanStudio_R1/LICENSE_REGISTRY.json','R1_input/HumanStudio_R1/Third_Party_Dependency_Registry.json',
 'R1_input/HumanStudio_R1/backups/Source_Backup_Manifest_R1.json',
 'R1_input/HumanStudio_R1/docs/R1_Bundle_License_Scan.json',
 'R1_input/HumanStudio_R1/research/R0/Humanoit_Public_Source_Manifest.json',
 'R1_input/HumanStudio_R1/research/R0/Humanoit_License_Audit.json',
 'R1_Batch3/LICENSE_REGISTRY.json','R1_Batch3/Third_Party_Dependency_Registry.json',
 'R1_Batch4/LICENSE_REGISTRY.json','R1_Batch4/package.json','R1_Batch4/third_party/npm_three_LICENSE',
 'R1_Batch4/third_party/Third_Party_Dependency_Registry.json','R1_Batch4/third_party/Minimal_Upstream_Audit.md',
 'R1_Batch4/adapters/humanoit/export/upstream/bake.js',
 'R1_Batch5/launch.mjs','R1_Batch5/package-portable.mjs','R1_Batch5/Start_Human_Studio.bat','R1_Batch5/start-human-studio.sh','R1_Batch5/PORTABLE_LAUNCH_zh.md',
 'R1_Batch5/tests/launch.test.mjs','R1_Batch5/tests/Launcher_Security_Report.json','R1_Batch5/tests/Portable_Inputs_Verified.json','R1_Batch5/docs/Portable_Package_Scope.md',
];
async function add(rel,optional=false){
 try{const data=await checkedRead(root,rel);selected.set(rel,{path:rel,bytes:data.length,sha256:sha(data)});}catch(e){if(!optional||e.code!=='ENOENT')throw e;}
}
for(const n of notices)await add(n);
for(const n of ['R1_Batch5/LICENSE_REGISTRY.json','R1_Batch5/START_HERE_zh.md','R1_Batch5/Batch5_Package_Manifest.json','R1_Batch5/editor/viewport.README.md'])await add(n,true);
for(const row of selected.values()){
 const bytes=await checkedRead(root,row.path,{expectedBytes:row.bytes,expectedSHA:row.sha256});
 const out=path.join(destination,row.path);await fs.mkdir(path.dirname(out),{recursive:true});await fs.writeFile(out,bytes,{flag:'wx',mode:row.path.endsWith('.sh')?0o755:0o644});
}
// Top-level convenience shortcuts, only invoke the packaged local launcher.
const topFiles={
 'START_HERE_zh.md':await fs.readFile(path.join(destination,'R1_Batch5/PORTABLE_LAUNCH_zh.md')),
 'Start_Human_Studio.bat':Buffer.from('@echo off\r\ncall "%~dp0R1_Batch5\\Start_Human_Studio.bat"\r\n','utf8'),
 'start-human-studio.sh':Buffer.from('#!/bin/sh\nexec sh "$(dirname "$0")/R1_Batch5/start-human-studio.sh" "$@"\n','utf8')
};
for(const [name,bytes] of Object.entries(topFiles)){
 await fs.writeFile(path.join(destination,name),bytes,{flag:'wx',mode:name.endsWith('.sh')?0o755:0o644});
 selected.set(name,{path:name,bytes:bytes.length,sha256:sha(bytes)});
}
const info={format:'humanstudio.r1-b5.local-package/1',policy:'private local internal-only; no public hosting/distribution',sourceAssets:inventory.summary.sourceAssets,sourceFiles:inventory.summary.sourceFiles,allowedRoutes:inventory.summary.routes,sourceManifests:inventory.summary.manifests,totalFiles:selected.size,totalBytes:[...selected.values()].reduce((n,x)=>n+x.bytes,0),files:[...selected.values()].sort((a,b)=>a.path.localeCompare(b.path))};
await fs.writeFile(path.join(destination,'PORTABLE_FILE_MANIFEST.json'),JSON.stringify(info,null,2)+'\n',{flag:'wx'});
// Repeat full route and portable manifest verification on copied package, not source.
const copied=await buildRoutes(destination);
if(copied.routes.size!==inventory.routes.size||copied.summary.sourceAssets!==inventory.summary.sourceAssets)throw Error('Package route mismatch');
for(const [url,r] of copied.routes)if(inventory.routes.get(url)?.sha256!==r.sha256)throw Error('Copied route differs: '+url);
console.log(JSON.stringify({passed:true,output:destination,files:selected.size,totalBytes:info.totalBytes,...copied.summary},null,2));
