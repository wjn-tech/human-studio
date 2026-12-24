import fs from 'node:fs/promises'; import path from 'node:path'; import zlib from 'node:zlib'; import {createHash} from 'node:crypto';import {fileURLToPath} from 'node:url';
const workspace=fileURLToPath(new URL('../../../',import.meta.url)), ROOT=path.join(workspace,'B6_Work/R1_Batch3'), REF=path.join(workspace,'B6_reference/R1_Batch3/reference'), OUT=fileURLToPath(new URL('./',import.meta.url));
const {createBodyRuntime}=await import(new URL('runtime/body-runtime.mjs','file://'+ROOT+'/').href);
const f=JSON.parse(await fs.readFile(path.join(REF,'fixtures.json'),'utf8'));
const model=await createBodyRuntime(rel=>fs.readFile(path.join(ROOT,rel)),{cacheSize:8}); const canonical=model.canonical(),base=canonical.v; const neutral=model.evaluate({}, {nails:true});
const sha=b=>createHash('sha256').update(b).digest('hex');
const baseline=path.join(workspace,'B6_reference/R1_Batch3/assets/body'),meshRoot=path.join(ROOT,'assets/body');
const metadata=JSON.parse(await fs.readFile(path.join(baseline,'mesh.json'),'utf8'));
const meshRole={positions:'v',faceCounts:'faceCounts',cornerIndices:'cornerIndices',triangles:'triangles',triangleCorners:'triangleCorners',normals:'normals',cornerNormals:'cornerNormals',uv:'uv'};
const raw=b=>Buffer.from(b.buffer,b.byteOffset,b.byteLength);
const originalBufferChecks=[];
for(const info of metadata.files){
 const expected=await fs.readFile(path.join(baseline,info.path)),actual=await fs.readFile(path.join(meshRoot,info.path));
 const key=meshRole[info.role.slice(5)],decoded=key==='v'?Float32Array.from(canonical.v):canonical[key];
 const check={path:info.path,expectedSHA256:info.sha256,baselineSHA256:sha(expected),workSHA256:sha(actual),runtimeSHA256:decoded?sha(raw(decoded)):null};
 check.pass=check.expectedSHA256===check.baselineSHA256&&check.workSHA256===check.expectedSHA256&&(!decoded||check.runtimeSHA256===check.expectedSHA256);
 originalBufferChecks.push(check);
}
if(!originalBufferChecks.every(x=>x.pass))throw Error('Frozen body asset buffer hash mismatch');
if(sha(raw(Float32Array.from(base)))!==f.body_base_sha256)throw Error('Body oracle base hash mismatch');
const read=async (row,key)=>{
 const z=await fs.readFile(path.join(REF,row[key]));if(sha(z)!==row[key+'_sha256'])throw Error('oracle gzip hash mismatch '+row.id);
 const u=zlib.gunzipSync(z);if(sha(u)!==row[key+'_uncompressed_sha256'])throw Error('oracle raw hash mismatch '+row.id);
 return new Float32Array(u.buffer.slice(u.byteOffset,u.byteOffset+u.byteLength));
};
const distStats=(a,ref,b)=>{
 if(a.length!==ref.length||a.length!==b.length)throw Error('shape mismatch');
 let e=new Float64Array(a.length/3),max=0,worst=0;
 for(let i=0;i<e.length;i++){let j=3*i, d=Math.hypot(a[j]-b[j]-ref[j],a[j+1]-b[j+1]-ref[j+1],a[j+2]-b[j+2]-ref[j+2]);e[i]=d;if(d>max){max=d;worst=i;}}
 e.sort();return {medianM:e[Math.floor((e.length-1)*.5)],p95M:e[Math.floor((e.length-1)*.95)],maxM:max,worstVertex:worst};};
const flattenNails=n=>Float64Array.from(f.nail_names.flatMap(name=>Array.from(n[name])));
const restNail=flattenNails(neutral.nails),rows=[],bad=[],stats={coords:0,nails:0,metrics:0,head:0,coeff:0,accepted:0,rejected:0,maxP95:0,maxMedian:0,maxActualTargetError:0},metricMax={},worst=[];
const tol=2e-7,metricTol=1e-8;const started=performance.now();
if(model.ids.join('|')!==f.parameter_order.join('|'))throw Error('Parameter order differs');
for(const row of f.cases){
 const out={id:row.id,kind:row.kind,expected:row.expected_status};let p=row.sliders,actual,sol;
 try{
   if(row.targets){sol=model.solve(row.targets,row.initial);p=sol.sliders;}
   actual=model.evaluate(p,{measurements:true,nails:true});out.actual='accepted';out.topologySignature=actual.topologySignature;
 }catch(e){out.actual='rejected';out.error=e.message;}
 if(row.expected_status!==out.actual){bad.push({...out,oracleError:row.error});rows.push(out);continue;}
 if(out.actual==='rejected'){stats.rejected++;rows.push(out);continue;}
 stats.accepted++;if(actual.topologySignature!==metadata.topology.signature)bad.push({...out,error:'unexpected evaluation topology signature'});
 const refV=await read(row,'geometry'),refN=await read(row,'nails'),n=flattenNails(actual.nails);
 out.body=distStats(actual.v,refV,base);out.nails=distStats(n,refN,restNail);
 let hErr=Math.abs(actual.h-row.head_z_m);out.headOffsetErrorM=hErr;
 let maxMetric=0,badMetric=[];for(const [k,v] of Object.entries(row.measurements)){
  const a=actual.measurements[k];if(v===null){if(!Number.isNaN(a)&&a!==null)badMetric.push(k);continue;}
  let d=Math.abs(a-v);if(!Number.isFinite(d)||d>metricTol)badMetric.push(k);maxMetric=Math.max(maxMetric,d);metricMax[k]=Math.max(metricMax[k]??0,d);
 }
 if(Object.keys(actual.measurements).length!==Object.keys(row.measurements).length)badMetric.push('metric count');
 out.maxMeasurementErrorSI=maxMetric;out.metricFailures=badMetric;
 let floor=Infinity,rim=0;for(let i=2;i<actual.v.length;i+=3)floor=Math.min(floor,actual.v[i]);for(const i of canonical.bodyRim){let j=3*i;rim=Math.max(rim,Math.hypot(actual.v[j]-base[j],actual.v[j+1]-base[j+1],actual.v[j+2]-base[j+2]-actual.h));}
 out.floorErrorM=Math.abs(floor-row.floor_z_m);out.legacyRimErrorM=rim;
 if(sol){
  let coeff=Math.max(0,...new Set([...Object.keys(row.solved_sliders),...Object.keys(p)]).values().map(k=>Math.abs((row.solved_sliders[k]??0)-(p[k]??0))));
  out.solverStage=sol.stage;out.coefficientMaxError=coeff;stats.coeff=Math.max(stats.coeff,coeff);
  const err=Object.entries(row.targets).map(([k,x])=>Math.abs(actual.measurements[model.registry[k]?.metric??k]-x));out.maxTargetErrorM=Math.max(...err);stats.maxActualTargetError=Math.max(stats.maxActualTargetError,out.maxTargetErrorM);
 }
 stats.coords=Math.max(stats.coords,out.body.maxM);stats.nails=Math.max(stats.nails,out.nails.maxM);stats.metrics=Math.max(stats.metrics,maxMetric);stats.head=Math.max(stats.head,hErr);stats.maxP95=Math.max(stats.maxP95,out.body.p95M);stats.maxMedian=Math.max(stats.maxMedian,out.body.medianM);
 if(out.body.maxM>tol||out.nails.maxM>tol||hErr>tol||badMetric.length||out.floorErrorM>tol||rim>tol||(sol&&(out.coefficientMaxError>1e-7||out.maxTargetErrorM>.00030001)))bad.push(out);
 worst.push({id:row.id,err:out.body.maxM});rows.push(out);
 if(rows.length%50===0)console.log('parity',rows.length,'failures',bad.length,'elapsed sec',((performance.now()-started)/1000).toFixed(1));
}
// caller mutation, reset, immutable neutral, invalid transaction preserving prior state.
let q=model.deform({height:.4});q.v.fill(123);const restored=model.deform({height:.4});let fresh=model.deform({});const immutableReset=fresh.v.every((v,i)=>v===base[i])&&restored.v[0]!==123;
let state=model.createState();state.setSymmetry(false);state.set('thumb_length_l',.4);let ref=state.exportPreset();let before=model.deform(state.state.sliders);let refused=false;try{state.setSymmetry(true);}catch{refused=true;}
let rejectedLeavesState=refused&&state.state.sliders.thumb_length_l!==0&&model.deform(state.state.sliders).v.every((v,i)=>v===before.v[i]);
state.reset();state.loadPreset(ref);let reloaded=model.deform(state.state.sliders);let presetExact=reloaded.v.every((x,i)=>x===before.v[i]);state.reset();let resetExact=model.deform(state.state.sliders).v.every((x,i)=>x===base[i]);
const again=model.canonical();
const eq=(a,b)=>a.length===b.length&&a.every((x,i)=>x===b[i]);
let uvExact=eq(again.uv,canonical.uv);let topologyExact=['faceCounts','cornerIndices','triangles','triangleCorners'].every(k=>eq(again[k],canonical[k]))&&again.topology.signature===metadata.topology.signature;
const restNailsExact=eq(flattenNails(model.evaluate({},{nails:true}).nails),restNail);
const sourceRuntimeSHA256=sha(await fs.readFile(path.join(ROOT,'runtime/body-runtime.mjs')));
const normalRuntimeSHA256=sha(await fs.readFile(path.join(ROOT,'runtime/normals/index.mjs')));
const controlsCovered=new Set(f.cases.filter(x=>x.kind==='single').flatMap(r=>Object.keys(r.sliders))).size;
const legalCombos=f.cases.filter(x=>x.kind==='legal_combination_candidate'&&x.expected_status==='accepted').length;
const result={status:bad.length||!immutableReset||!rejectedLeavesState||!presetExact||!resetExact||!topologyExact||!uvExact||!restNailsExact||stats.accepted!==486||stats.rejected!==92?'FAIL':'PASS', scope:'B6_Work native JS complete ordered runtime versus frozen B3 independent Python oracle; Float32 delta oracle quantization recorded separately; P1.8 rigid legacy offset only, V2 head not assembled', sourceRuntimeSHA256,normalRuntimeSHA256,originalBufferChecks,restNailsExact,counts:f.counts, cases:rows.length,controlsCovered,legalCombos,stats,metricMax,thresholds:{positionM:tol,measurementsSI:metricTol,coefficient:1e-7,dimensionTargetToleranceM:.0003},immutableReset,rejectedLeavesState,presetExact,resetExact,topologyExact,uvExact,elapsedMs:performance.now()-started,failures:bad,rows};
await fs.writeFile(path.join(OUT,'B6_Morph_Parity_Report.json'),JSON.stringify(result,null,2)+'\n');
console.log(JSON.stringify({...result,rows:undefined,metricMax:undefined,failures:bad.slice(0,10)},null,2));if(result.status!=='PASS')process.exitCode=1;
