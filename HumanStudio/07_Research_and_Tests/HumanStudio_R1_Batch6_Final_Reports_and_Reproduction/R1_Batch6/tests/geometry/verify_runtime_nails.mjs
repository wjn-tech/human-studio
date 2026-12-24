import fs from 'node:fs/promises';import {createHash} from 'node:crypto';import {fileURLToPath} from 'node:url';import path from 'node:path';
const workspace=fileURLToPath(new URL('../../../',import.meta.url)),root=path.join(workspace,'B6_Work/R1_Batch3');
const file=new URL('./Source_Nail_Binding_Report.json',import.meta.url);
const {createBodyRuntime}=await import(new URL('runtime/body-runtime.mjs','file://'+root+'/').href);
const m=await createBodyRuntime(rel=>fs.readFile(path.join(root,rel)));const n=m.evaluate({},{nails:true}).nails;
const a=JSON.parse(await fs.readFile(file));
for(const row of a.records){
 const x=n[row.name],h=createHash('sha256').update(Buffer.from(x.buffer,x.byteOffset,x.byteLength)).digest('hex');row.runtimeNeutralSHA256=h;row.runtimeNeutralExact=h===row.restSHA256;
}
a.runtimeNeutralAllExact=a.records.every(x=>x.runtimeNeutralExact);await fs.writeFile(file,JSON.stringify(a,null,2)+'\n');console.log({runtimeNeutralAllExact:a.runtimeNeutralAllExact});if(!a.runtimeNeutralAllExact)process.exitCode=1;
