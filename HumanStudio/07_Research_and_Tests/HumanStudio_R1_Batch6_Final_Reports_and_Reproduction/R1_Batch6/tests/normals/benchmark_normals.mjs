import {readFile,writeFile} from 'node:fs/promises';
import {resolve,dirname} from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {createHash} from 'node:crypto';
import os from 'node:os';
const ROOT=resolve(dirname(fileURLToPath(import.meta.url)),'../../..');
const oldRoot=resolve(ROOT,process.argv[2]??'B6_baseline/R1_Batch3'),newRoot=resolve(ROOT,process.argv[3]??'B6_Work/R1_Batch3');
const importAt=(r,p)=>import(pathToFileURL(resolve(r,p)).href);
const reader=root=>p=>readFile(resolve(root,p));
const [oldN,newN,{loadFrozenMesh},{createBodyRuntime}]=await Promise.all([importAt(oldRoot,'runtime/normals/index.mjs'),importAt(newRoot,'runtime/normals/index.mjs'),importAt(oldRoot,'runtime/frozen-mesh.mjs'),importAt(oldRoot,'runtime/body-runtime.mjs')]);
const mesh=await loadFrozenMesh(reader(oldRoot));
const [a,b,rt]=await Promise.all([oldN.loadNormalFields(reader(oldRoot),mesh),newN.loadNormalFields(reader(newRoot),mesh),createBodyRuntime(reader(oldRoot))]);
const original=JSON.parse(await readFile(resolve(ROOT,'B6_reference/R1_Batch3/tests/Normal_Update_Parity_Report.json'),'utf8'));
const plans=original.cases.map(x=>({label:x.label,sliders:x.sliders}));
plans.push({label:'height-down',sliders:{height:-1}},{label:'neck-shoulder',sliders:{neck_length:.7,shoulder_width:-.55}},{label:'extremity-extras',sliders:{palm_length:.7,foot_length:-.4,forearm_length:.3}},{label:'composite',sliders:{height:.4,body_width:-.3,waist:.4,glute_projection:-.7,calf_circ:.35,neck_depth:.4}});
const poses=plans.map(p=>({...p,v:rt.deform(p.sliders).v}));
const compare=(before,after)=>{
 let exact=0,maxCoordinate=0,angles=[];
 for(let j=0;j<before.length;j++){
  if(Object.is(before[j],after[j]))exact++;
  maxCoordinate=Math.max(maxCoordinate,Math.abs(before[j]-after[j]));
 }
 for(let i=0;i<before.length;i+=3){
   const x=before[i],y=before[i+1],z=before[i+2],u=after[i],v=after[i+1],w=after[i+2];
   const cross=Math.hypot(y*w-z*v,z*u-x*w,x*v-y*u),dot=x*u+y*v+z*w;
   angles.push(Math.atan2(cross,dot)*180/Math.PI);
 }
 angles.sort((a,b)=>a-b); const q=f=>angles[Math.floor((angles.length-1)*f)];
 return {coordinateCount:before.length,bitExactCoordinates:exact,maxCoordinateError:maxCoordinate,medianDeg:q(.5),p95Deg:q(.95),maxDeg:q(1)};
};
function stats(a){let b=a.slice().sort((a,b)=>a-b);const q=f=>b[Math.floor((b.length-1)*f)];return{count:b.length,minMs:b[0],medianMs:q(.5),p95Ms:q(.95),maxMs:q(1),meanMs:b.reduce((x,y)=>x+y,0)/b.length};}
const elapsed=(fn,v,t)=>{const s=performance.now();let r=fn(v,t);return[r,performance.now()-s]};
const comparisons=[];
for(const p of poses){
 const x=oldN.computeNormals(p.v,a),y=newN.computeNormals(p.v,b);
 comparisons.push({label:p.label,sliders:p.sliders,vertex:compare(x.vertex,y.vertex),corner:compare(x.corner,y.corner),neutralBitExact:p.label==='neutral'?y.vertex.every((v,i)=>Object.is(v,mesh.normals[i]))&&y.corner.every((v,i)=>Object.is(v,mesh.cornerNormals[i])):null});
}
// Warm JIT for morphed and neutral cases independently. No timing of loading,
// state deformation, or result comparison. Alternate old/new order.
for(let r=0;r<2;r++)for(const p of poses){oldN.computeNormals(p.v,a);newN.computeNormals(p.v,b);}
const times=poses.map(p=>({label:p.label,old:[],new:[]}));
for(let repeat=0;repeat<5;repeat++){
 for(let step=0;step<poses.length;step++){
  const i=(step+repeat)%poses.length,p=poses[i],t=times[i];
  if((repeat+step)%2){
   t.new.push(elapsed(newN.computeNormals,p.v,b)[1]);t.old.push(elapsed(oldN.computeNormals,p.v,a)[1]);
  }else{
   t.old.push(elapsed(oldN.computeNormals,p.v,a)[1]);t.new.push(elapsed(newN.computeNormals,p.v,b)[1]);
  }
 }
}
const oldMorph=stats(times.filter(x=>x.label!=='neutral').flatMap(x=>x.old)),newMorph=stats(times.filter(x=>x.label!=='neutral').flatMap(x=>x.new));
const referenceVertexMax=Math.max(...original.cases.map(x=>x.vertex.maxDeg)),referenceCornerMax=Math.max(...original.cases.map(x=>x.corner.maxDeg));
const maximumComparison=Math.max(...comparisons.flatMap(c=>[c.vertex.maxDeg,c.corner.maxDeg]));
const bitExact=comparisons.every(c=>[c.vertex,c.corner].every(a=>a.bitExactCoordinates===a.coordinateCount));
const hash=async p=>createHash('sha256').update(await readFile(p)).digest('hex');
const report={
 mode:'same-machine Node benchmark of old and optimized computeNormals only; actual unchanged native B3 deformation states; 2 warmup sweeps and 5 alternating measured runs per pose; prior Blender report linked, no false new Blender measurement claim',
 node:process.version,cpu:os.cpus()[0]?.model,platform:process.platform,topology:mesh.meta.topology.signature,
 originalModuleSHA256:await hash(resolve(oldRoot,'runtime/normals/index.mjs')),optimizedModuleSHA256:await hash(resolve(newRoot,'runtime/normals/index.mjs')),
 cases:comparisons,benchmarkPerCase:times.map(x=>({label:x.label,old:stats(x.old),new:stats(x.new),rawOldMs:x.old,rawNewMs:x.new})),
 morphOld:oldMorph,morphOptimized:newMorph,medianSpeedup:oldMorph.medianMs/newMorph.medianMs,p95Speedup:oldMorph.p95Ms/newMorph.p95Ms,neutralOld:stats(times[0].old),neutralOptimized:stats(times[0].new),
 bitExactAllCases:bitExact,maximumOldVsOptimizedAngleDeg:maximumComparison,
 originalEightBlenderComparisonRetainedByBitExactness:bitExact,priorActualBlenderReport:'B6_reference/R1_Batch3/tests/Normal_Update_Parity_Report.json',priorActualBlenderMaxVertexDeg:referenceVertexMax,priorActualBlenderMaxCornerDeg:referenceCornerMax,
 pass:bitExact&&comparisons[0].neutralBitExact&&newMorph.medianMs<oldMorph.medianMs&&newMorph.p95Ms<oldMorph.p95Ms
};
await writeFile(resolve(dirname(fileURLToPath(import.meta.url)),'Normal_Optimization_Report.json'),JSON.stringify(report,null,2)+'\n');
console.log(JSON.stringify({pass:report.pass,bitExact,maximumComparison,oldMorph,newMorph,medianSpeedup:report.medianSpeedup,p95Speedup:report.p95Speedup,priorActualBlenderMaxVertexDeg:referenceVertexMax,priorActualBlenderMaxCornerDeg:referenceCornerMax},null,2));
process.exitCode=report.pass?0:1;
