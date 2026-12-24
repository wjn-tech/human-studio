/** Human Studio R1 Batch5 editor state orchestration.
 * The source of truth is the existing B3 ParameterState and verified B4 assembly.
 * No model changes or substitute approximate normals.
 */
import {ParameterState,builtinPresets,registry,ids,sideIds} from '../../R1_Batch3/runtime/parameters/index.mjs';
import {buildQuickQuality} from './quick-quality.mjs';
const clone=v=>structuredClone(v);
const same=(a,b)=>a.symmetry_locked===b.symmetry_locked&&ids.every(k=>a.sliders[k]===b.sliders[k]);
const eq=(a,b)=>a?.length===b?.length&&a.every((v,i)=>v===b[i]);
const ensure=(x,m)=>{if(!x)throw Error(m);};
export async function createEditorController({assembly,workerClient=null,settleMs=80,qualityGate=null}={}){
 ensure(assembly?.bodyRuntime&&assembly.evaluate&&assembly.snapshot,'Verified B4 assembly required');
 ensure(Number.isFinite(settleMs)&&settleMs>=0,'Invalid settleMs');
 const runtime=assembly.bodyRuntime;
 ensure(runtime.ids.length===92&&runtime.ids.every((x,i)=>x===ids[i]),'B3 registry mismatch');
 const canonical=runtime.canonical();
 const quickCheck=qualityGate??buildQuickQuality(canonical);
 let worker=workerClient,workerWarning=null;
 if(worker){try{await worker.init();}catch(e){workerWarning='B3 worker initialization failed; exact scheduled fallback: '+e.message;worker.close?.();worker=null;}}
 let revision=0,drag=null,lastPreview=null,quality=null,phase='pending',error=null,busy=null,disposed=false,timer=null,inflight=false,waiters=[],latestQuick=null;
 const listeners=new Map();
 let lastPreviewParams=null;
 // All state transitions use B3 float32 UI state normalization and conflict
 // logic; the synchronous pure transaction callback checks exact geometry
 // and nail carrier data before any commit to history.
 let transactionPose=null;
 function makeParamState(){return new ParameterState({
   canonicalId:runtime.canonicalId,measure:runtime.measure,
   apply:p=>{
     // A drag commit/initialization reuses only the internally held exact validated pose for identical values.
     // No listener or return value can mutate this cache. A new shape still evaluates authoritative B3.
     transactionPose=lastPreview&&lastPreviewParams&&ids.every(k=>lastPreviewParams[k]===p[k])?lastPreview.result:runtime.evaluate(p,{nails:true,normals:false,measurements:false});
     ensure(transactionPose.topologySignature===canonical.topology.signature,'Invalid body topology in preview');
   }
 });}
 const main=makeParamState();
 const active=()=>drag?.state??main;
 function snapshot(){
   const s=active().state;
   return {sliders:{...s.sliders},symmetryLocked:s.symmetry_locked,canUndo:!drag&&main.canUndo,canRedo:!drag&&main.canRedo,revision,
      quality:phase,pending:phase==='pending'||phase==='running',error,busy,dragging:!!drag,
      measurements:quality?.revision===revision?clone(quality.pose.measurements):null,
      workerActive:!!worker,workerWarning,lastQuickQuality:latestQuick?clone(latestQuick):null};
 }
 function event(type,extra={}){
   // Full, defensively cloned payload remains the default public contract.
   // State-only observers can opt out before expensive typed-array structured clones.
   let state=null;const eventRevision=revision;
   for(const [fn,subscription] of listeners){
    if(subscription.types&&!subscription.types.has(type))continue;
    try{
      if(state===null)state=snapshot();
      const payload={type,revision:eventRevision,state};
      for(const [k,v] of Object.entries(extra)){
       if(k==='result'&&!subscription.includeResult)continue;
       if(k==='pose'&&!subscription.includePose)continue;
       payload[k]=v;
      }
      fn(clone(payload));
    }catch(err){/* Subscriber UI failure cannot change controller state. */ console.error('Editor subscriber:',err);}
   }
 }
 function fail(e){error=String(e?.message??e);event('error',{message:error});return e instanceof Error?e:Error(error);}
 function assertLive(){ensure(!disposed,'Editor controller disposed');}
 function clearTimer(){if(timer!==null){clearTimeout(timer);timer=null;}}
 function previewPose(){
   const p=active().state.sliders;
   if(transactionPose){const r=transactionPose;transactionPose=null;return r;}
   return runtime.evaluate(p,{nails:true,normals:false,measurements:false});
 }
 function schedule(){
   if(disposed)return;
   clearTimer();timer=setTimeout(()=>{timer=null;void runExact();},settleMs);
 }
 function publish(){
   revision++;phase='pending';error=null;quality=null;latestQuick=null;
   lastPreview={revision,result:previewPose(),kind:'exact geometry only; normals and measurements pending'};
   lastPreviewParams={...active().state.sliders};
   event('state');event('preview',{result:lastPreview.result,kind:lastPreview.kind});schedule();
 }
 function mutate(fn){
  assertLive();const before=active().state;transactionPose=null;
  try{
    const result=fn(active());
    if(!same(before,active().state))publish();else{error=null;event('state');}
    return snapshot();
  }catch(e){transactionPose=null;throw fail(e);}
 }
 function noDrag(){ensure(!drag,'Please close or cancel the current slide drag');}
 function updateQualityFromWorker(row,p){
   const exact=assembly.evaluate(p,{normals:false,measurements:false});
   const g=exact.components.body.geometry;
   ensure(row.topologySignature===canonical.topology.signature&&eq(row.v,g.positions)&&row.h===exact.headOffsetLegacyM,'Worker/main body geometry or head offset mismatch');
   ensure(row.normals?.length===g.positions.length&&row.cornerNormals?.length===g.cornerCount*3&&row.measurements,'Worker exact quality output incomplete');
   ensure(row.normals.every(Number.isFinite)&&row.cornerNormals.every(Number.isFinite),'Nonfinite exact worker normals');
   // Geometry and head placement still come through the verified B4 assembly.
   // Worker provides the exact B3 normal/measurement payload for same revision.
   g.normals=row.normals.slice();g.cornerNormals=row.cornerNormals.slice();
   exact.components.body.normalUpdate='B3 high-accuracy recreated custom corner normals (worker exact revision)';
   exact.measurements=clone(row.measurements);
   for(const n of exact.components.nails.components)ensure(eq(row.nails?.[n.id],n.geometry.positions),'Worker/main nail carrier mismatch '+n.id);
   assembly.synchronizePose?.(exact,row);
   return exact;
 }
 function poseFromAssembly(result){
   const g=result.components.body.geometry;
   return {v:g.positions.slice(),h:result.headOffsetLegacyM,normals:g.normals.slice(),cornerNormals:g.cornerNormals.slice(),
      topologySignature:g.signature,nails:Object.fromEntries(result.components.nails.components.map(n=>[n.id,n.geometry.positions.slice()])),measurements:clone(result.measurements)};
 }
 function qualitySnapshot(metadataOnly=false){return metadataOnly?{revision:quality.revision,measurements:clone(quality.pose.measurements)}:clone(quality);}
 function settleWaiters(err=null){const w=waiters;waiters=[];for(const row of w)if(err)row.reject(err);else row.resolve(qualitySnapshot(row.metadataOnly));}
 async function runExact(){
   if(disposed||inflight)return;
   if(busy==='solving'){schedule();return;}
   if(quality?.revision===revision)return;
   inflight=true;const r=revision,p={...active().state.sliders};phase='running';event('state');
   try{
     let result,pose;
     if(worker){
       try{
        const response=await worker.evaluate(p,{normals:true,measurements:true,nails:true});
        if(disposed)return;
        if(r!==revision)return; // reject stale before expensive assembly copy
        pose=response.result??response;result=updateQualityFromWorker(pose,p);
       }catch(e){
        if(disposed||r!==revision)return;
        workerWarning='B3 worker error; exact scheduled fallback: '+e.message;
        worker.close?.();worker=null;
       }
     }
     if(!result){
       if(disposed||r!==revision)return;
       result=assembly.evaluate(p,{normals:true,measurements:true});
       pose=poseFromAssembly(result);
     }
     if(disposed||r!==revision)return;
     ensure(result.joined===false&&result.productionReady===false,'Unexpected assembly policy state');
     quality={revision:r,result,pose,kind:'final exact B3 body geometry and source-consistent normal update; B4 separate component preview'};
     phase='ready';event('quality',{...quality});settleWaiters();
   }catch(e){if(!disposed&&r===revision){phase='error';fail(e);settleWaiters(e);}}
   finally{
    inflight=false;if(!disposed&&revision!==r&&timer===null)schedule();
   }
 }
 function beginDrag(){assertLive();try{ensure(!drag,'Slider Drag Service');const state=makeParamState();state.setParams(main.state.sliders,{symmetryLocked:main.state.symmetry_locked});transactionPose=null;drag={state};error=null;event('state');return snapshot();}catch(e){throw fail(e);}}
 function endDrag(){
   assertLive();if(!drag)return snapshot();
   const final=drag.state.state;try{
      main.setParams(final.sliders,{symmetryLocked:final.symmetry_locked});transactionPose=null;drag=null;error=null;
      // Current geometry/revision already corresponds to the draft. The
      // committed state gets exactly one original ParameterState undo entry.
      event('state');return snapshot();
   }catch(e){throw fail(e);}
 }
 function cancelDrag(){
   assertLive();if(!drag)return snapshot();
   const draft=drag.state.state;drag=null;transactionPose=null;
   if(!same(draft,main.state))publish();else event('state');
   return snapshot();
 }
 async function solveTargets(targets,{unit='m'}={}){
   assertLive();try{
    noDrag();ensure(!busy,'_Other Organiser');ensure(unit==='cm'||unit==='m','Unsupported physical unit');ensure(targets&&typeof targets==='object'&&!Array.isArray(targets),'Physical targets must be an object');
    const request=Object.fromEntries(Object.entries(targets).map(([k,v])=>{ensure(typeof v==='number'&&Number.isFinite(v)&&v>0,'Physical target must be finite positive');return [k,unit==='cm'?v/100:v];}));
    const r=revision,p={...main.state.sliders},locked=main.state.symmetry_locked;
    busy='solving';error=null;event('state');
    let answer;
    try{
     if(worker){
      const response=await worker.solve(request,p);answer=response.result??response;
     }else{
      // Yield so the pending state paints; exact B3 numeric inverse in local fallback.
      await new Promise(resolve=>setTimeout(resolve,0));answer=runtime.solve(request,p);
     }
     ensure(!disposed&&revision===r&&!drag,'The size solver has expired, not applied');
     // Render current panel float32 state before reporting actual achieved
     // dimensions; worker solver's unquantized estimate is not the panel value.
     mutate(s=>s.setParams(answer.sliders,{symmetryLocked:locked}));
     const finalRevision=revision;busy='finalizing';
     if(quality?.revision!==revision)schedule();
     const q=await waitForQualityMetadata();ensure(q.revision===finalRevision,'The status changed after the size solver was completed, no old measurements were returned');
     return {...answer,sliders:snapshot().sliders,measured:q.measurements,revision:finalRevision,unit:'m'};
    }finally{busy=null;if(!disposed)event('state');}
   }catch(e){throw fail(e);}
 }
 function resetRegion(regionOrIds){
   return mutate(s=>{
     const keys=Array.isArray(regionOrIds)?regionOrIds:ids.filter(id=>{
       const r=registry[id],tokens=[r.group,...(r.regions??[]),...(r.regions??[]).flatMap(x=>String(x).split('、'))];
       return tokens.includes(regionOrIds);
     });
     ensure(keys.length>0&&keys.every(k=>ids.includes(k)),'Unknown/empty region or control ID');
     const next={...s.state.sliders};for(const k of keys)next[k]=0;
     return s.setParams(next);
   });
 }
 function waitForQualityInternal(metadataOnly=false){
   assertLive();if(quality?.revision===revision)return Promise.resolve(qualitySnapshot(metadataOnly));
   if(phase==='error')return Promise.reject(Error(error??'Exact quality evaluation failed'));
   return new Promise((resolve,reject)=>{waiters.push({resolve,reject,metadataOnly});if(!inflight){clearTimer();timer=setTimeout(()=>{timer=null;void runExact();},0);}});
 }
 const waitForQuality=()=>waitForQualityInternal(false);
 const waitForQualityMetadata=()=>waitForQualityInternal(true);
 async function exportPreset(){const q=await waitForQualityMetadata(),s=snapshot();ensure(q.revision===s.revision,'Preset snapshot expired');
   // Same original B3 preset format with measurement of final quantized state.
   return {schema:'human-studio-body-lab-v1',canonical_id:runtime.canonicalId,sliders:s.sliders,symmetry_locked:s.symmetryLocked,measured_si:q.measurements};
 }
 function randomize(seed){
   let report=null;
   mutate(st=>st.randomize(seed,p=>{
      const quantized=Object.fromEntries(Object.entries(p).map(([k,v])=>[k,Math.fround(v)]));
      const pose=runtime.evaluate(quantized,{nails:false,normals:false,measurements:false});
      report=quickCheck(pose);
      return report?.pass===true;
   }));
   latestQuick=report;event('state');return snapshot();
 }
 function checkQuality(){
   assertLive();try{const pose=runtime.evaluate(active().state.sliders,{nails:false,normals:false,measurements:false});
      latestQuick=quickCheck(pose);event('state');return clone(latestQuick);
   }catch(e){throw fail(e);}
 }
 function dispose(){
   if(disposed)return;disposed=true;clearTimer();worker?.close?.();worker=null;settleWaiters(Error('Editor controller disposed'));listeners.clear();
 }
 const api=Object.freeze({ids,registry,builtinPresets,getState:snapshot,subscribe(fn,{types=null,includeResult=true,includePose=true}={}){assertLive();ensure(typeof fn==='function','Subscriber callback required');ensure(types===null||Array.isArray(types)&&types.every(t=>['state','preview','quality','error'].includes(t)),'Invalid subscriber event filter');listeners.set(fn,{types:types===null?null:new Set(types),includeResult:includeResult!==false,includePose:includePose!==false});return ()=>listeners.delete(fn);},
   getPreview:()=>lastPreview?clone(lastPreview):null,getQuality:()=>quality?.revision===revision?clone(quality):null,
   rangeFor:id=>active().rangeFor(id),set:(id,value)=>mutate(st=>st.set(id,value)),
   setParams:(values,{symmetryLocked=active().state.symmetry_locked}={})=>mutate(st=>st.setParams(values,{symmetryLocked})),
   setSymmetry:locked=>mutate(st=>st.setSymmetry(locked)),reset:id=>mutate(st=>st.reset(id)),resetRegion,
   beginDrag,endDrag,cancelDrag,undo:()=>mutate(st=>{noDrag();return st.undo();}),redo:()=>mutate(st=>{noDrag();return st.redo();}),
   loadBuiltin:name=>mutate(st=>st.loadBuiltin(name)),loadPreset:p=>mutate(st=>st.loadPreset(typeof p==='string'?JSON.parse(p):p)),
   solveTargets,exportPreset,exportPresetJSON:async()=>JSON.stringify(await exportPreset(),null,2),randomize,checkQuality,waitForQuality,dispose});
 // Neutral preview before any user edit; subscribers can getPreview/getState
 // immediately, and exact quality is scheduled after returning.
 lastPreview={revision,result:runtime.evaluate({}, {nails:true,normals:false,measurements:false}),kind:'exact geometry only; normals and measurements pending'};
 lastPreviewParams={...main.state.sliders};
 schedule();return api;
}
