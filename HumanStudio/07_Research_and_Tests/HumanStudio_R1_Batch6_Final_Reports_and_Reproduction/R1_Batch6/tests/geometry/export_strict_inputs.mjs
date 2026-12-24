import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
const workspace=fileURLToPath(new URL('../../../',import.meta.url));
const root=path.join(workspace,'B6_Work/R1_Batch3'),reference=path.join(workspace,'B6_reference/R1_Batch3/reference'),out=fileURLToPath(new URL('./strict_inputs/',import.meta.url));
const {createBodyRuntime}=await import(new URL('runtime/body-runtime.mjs','file://'+root+'/').href);
const model=await createBodyRuntime(rel=>fs.readFile(path.join(root,rel)),{cacheSize:4});
const f=JSON.parse(await fs.readFile(path.join(reference,'fixtures.json')));
const cases=f.cases.filter(x=>x.expected_status==='accepted'&&(x.kind==='legal_combination_candidate'||x.kind==='targeted_combination'||x.kind==='asymmetry'||x.id==='neutral'));
const sha=b=>createHash('sha256').update(b).digest('hex');
await fs.mkdir(out,{recursive:true});
const rows=[];
const source=await fs.readFile(path.join(root,'runtime/body-runtime.mjs'));
for(const r of cases){
 const v=model.deform(r.sliders),b=Buffer.from(v.v.buffer,v.v.byteOffset,v.v.byteLength);
 await fs.writeFile(path.join(out,r.id+'.f64'),b);
 rows.push({id:r.id,kind:r.kind,sliders:r.sliders,h:v.h,bytes:b.byteLength,sha256:sha(b)});
}
await fs.writeFile(path.join(out,'cases.json'),JSON.stringify({runtimeSourceSHA256:sha(source),cases:rows},null,2));
console.log(JSON.stringify({cases:rows.length,lhs:rows.filter(r=>r.kind==='legal_combination_candidate').length,runtimeSourceSHA256:sha(source)},null,2));
