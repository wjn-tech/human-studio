import {loadBrowserComponentCatalog} from '/R1_Batch4/assembly/component-catalog.mjs';
import {createIntegratedV2Assembly,loadBrowserV2Bundle} from './v2-assembly.mjs';
import {createBrowserBodyRuntime} from '/R1_Batch3/runtime/body-runtime.mjs';
import {createWorkerClient} from '/R1_Batch3/runtime/body-worker-client.mjs';
import {registry,builtinPresets,ids} from '/R1_Batch3/runtime/parameters/index.mjs';
import {createEditorController} from './controller.mjs';
import {mountBodyPanel} from './body-panel.mjs';
import {mountInspector} from './inspector.mjs';
import {createViewport} from './viewport.mjs';
import {exportCurrent} from './export-current.mjs';
const $=id=>document.getElementById(id);
const $all=(sel)=>Array.from(document.querySelectorAll(sel));
const BUNDLE='/R1_input/HumanStudio_R1/assets/bundle/';
let toastTimer,controller,viewport,catalog,assembly,v2Bundle,lastExportInfo,lastQuality,inspector,bodyPanel;
function toast(message,error=false){let t=$('toast');t.textContent=typeof message==='string'?message:message?.message??String(message);t.classList.toggle('error',error);t.hidden=false;clearTimeout(toastTimer);toastTimer=setTimeout(()=>t.hidden=true,3900);}
function setNotice(text,error=false){let v=$('init-status');v.textContent=text;v.classList.toggle('error',error);v.hidden=false;}
function setTopState(state){
 $('undo').disabled=!state.canUndo;$('redo').disabled=!state.canRedo;$('export').disabled=!!state.pending||!lastQuality;
 $('runtime-status').textContent='Native JS · 92 parameters';
 $('quality-status').textContent=state.pending?'Calculating high-quality lines/Measurement…':state.error?'Input rejected, last valid status maintained':'Current data synchronized';
}
function rawPose(x){if(!x?.components)return x;const b=x.components.body.geometry;return {v:b.positions,h:x.headOffsetLegacyM,normals:b.normals,cornerNormals:b.cornerNormals,nails:Object.fromEntries(x.components.nails.components.map(n=>[n.id,n.geometry.positions])),topologySignature:b.signature};}
async function updateViewport(result,preview=false,revision=null){
 if(!result)return;
 try{await viewport.update(result,{preview,revision});}catch(e){console.error('View update:',e);toast('The visual update failed：'+e.message,true);}
}
function chooseDock(name){$('workbench').dataset.dock=name;$all('[data-dock]').filter(el=>el.tagName==='BUTTON').forEach(b=>b.classList.toggle('is-active',b.dataset.dock===name));if(name==='view')viewport?.resize?.();}
function lab(name){
 $all('[data-lab]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.lab===name)));
 $('body-panel').hidden=name!=='body';$('module-placeholder').hidden=name==='body';
 if(name!=='body'){
   const title={face:'Face Lab · Face',pose:'Pose Lab · Posture',hair:'Hair Lab · Hair.',clothing:'Clothing Lab · Clothing'}[name]??name;
   const text={face:'P2.3R Batch4 V2 The actual components of the neck, eyeball, eyelid, eyebrow, nose, and mouth are loaded. Currently, only static integration is available; facial parameters, expressions and bones are not developed.。',pose:'Bones and moss interfaces are registered, no bones are currently officially produced and no animations are performed。',hair:'Wire editing, headline anchor and hair simulation interfaces have been declared; no hair module is available yet bound。',clothing:'Decreasing, sewping, fit and simulation interfaces stated; no formal clothing generation is currently available。'}[name];
   const el=$('module-placeholder');el.replaceChildren();let h=document.createElement('h2');h.textContent=title;let p=document.createElement('p');p.textContent=text;el.append(h,p);
 }
 inspector?.setTab?.(name);
 if(innerWidth<=760)chooseDock(name==='body'?'controls':'inspector');
}
function bindGlobal(){
 $('undo').addEventListener('click',()=>{try{controller.undo();}catch(e){toast(e,true);}});
 $('redo').addEventListener('click',()=>{try{controller.redo();}catch(e){toast(e,true);}});
 $all('[data-lab]').forEach(b=>b.addEventListener('click',()=>lab(b.dataset.lab)));
 $all('button[data-dock]').forEach(b=>b.addEventListener('click',()=>chooseDock(b.dataset.dock)));
 $all('[data-view]').forEach(b=>b.addEventListener('click',()=>{viewport.setView(b.dataset.view==='side'?'right':b.dataset.view==='perspective'?'three-quarter':b.dataset.view);$all('[data-view]').forEach(z=>z.classList.toggle('is-active',z===b));}));
 $all('[data-mode]').forEach(b=>b.addEventListener('click',async()=>{try{await viewport.setMode(b.dataset.mode==='skin'?'realistic':b.dataset.mode);$all('[data-mode]').forEach(z=>z.classList.toggle('is-active',z===b));$('view-status').textContent=b.dataset.mode==='skin'?'Body original drawings / V2 Area skin and actual iris · Real time PBR Approximation':b.dataset.mode==='wire'?'Real polygonal border':'Clay preview · Engineering review';}catch(e){toast(e,true);}}));
 $('view-fit').addEventListener('click',()=>viewport.fit());
 function visibility(){viewport.setVisibility({head:$('show-head').checked,nails:$('show-nails').checked});viewport.setCoverage($('show-coverage').checked);}
 ['show-head','show-nails','show-coverage'].forEach(id=>$(id).addEventListener('change',visibility));
 $('export').addEventListener('click',()=>{$('export-status').textContent='';$('export-dialog').showModal();});
 $('export-close').addEventListener('click',()=>$('export-dialog').close());
 async function doExport(part){
  const out=$('export-status');out.textContent='Waiting for current precise form…';$('export-body').disabled=$('export-head').disabled=$('export-full').disabled=true;
  try{const q=await controller.waitForQuality();out.textContent='Generating '+(part==='body'?'Body':part==='full'?'Complete V2 Static Component':'Independence V2 Head')+' GLB…';lastExportInfo=await exportCurrent(q.result,{part,v2Bundle,bodyTextures:catalog.describe('body.textures.p23m'),bodyAssetRoot:BUNDLE,parameters:controller.getState().sliders,revision:q.revision,download:true,isCurrent:()=>controller.getState().revision===q.revision});out.textContent='Internal static generated GLB。';toast('Export succeeded：'+part+' GLB');}
  catch(e){out.textContent='Export failed：'+e.message;toast(e,true);}
  finally{$('export-body').disabled=$('export-head').disabled=$('export-full').disabled=false;}
 }
 $('export-full').addEventListener('click',()=>doExport('full'));$('export-body').addEventListener('click',()=>doExport('body'));$('export-head').addEventListener('click',()=>doExport('head'));
 document.addEventListener('keydown',e=>{if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='z'&&!['INPUT','TEXTAREA'].includes(document.activeElement?.tagName)){e.preventDefault();try{e.shiftKey?controller.redo():controller.undo();}catch(x){toast(x,true);}}});
}
try{
 const started=performance.now();setNotice('Validation of original R1 The body and eventually. V2 Independent Component…');
 [catalog,v2Bundle]=await Promise.all([loadBrowserComponentCatalog(BUNDLE),loadBrowserV2Bundle('/V2_assets/v2_bundle/')]);
 setNotice('Original assets verified · Starting 92 Entries…');
 const model=await createBrowserBodyRuntime('/R1_Batch3/');
 assembly=await createIntegratedV2Assembly({catalog,bodyRuntime:model,v2Bundle});
 let workerClient=null;try{workerClient=createWorkerClient();}catch(e){console.warn('Worker unavailable, exact main-thread fallback',e);}
 controller=await createEditorController({assembly,workerClient});
 setNotice('Generate real visual and measurement controls…');
 viewport=await createViewport({container:$('viewport'),model,headSource:assembly.actors().get('v2.head').geometry,v2Actors:assembly.actors(),v2Bundle,nailSources:catalog.meshes('body.nails.v14'),bodyTextures:catalog.describe('body.textures.p23m'),assetRoot:BUNDLE});
 $('viewport').querySelector('.viewport-loading')?.remove();
 bodyPanel=mountBodyPanel($('body-panel'),controller,{registry,builtinPresets});
 inspector=mountInspector($('inspector'),controller);
 controller.subscribe(e=>{
  const s=e.state??controller.getState();setTopState(s);
  if(e.type==='preview')updateViewport(e.result,true,e.revision);
  if(e.type==='quality'){lastQuality={result:e.result,revision:e.revision};updateViewport(e.result,false,e.revision);setTopState(controller.getState());}
  if(e.type==='error')toast(e.message??s.error??'Parameters not bound',true);
 },{types:['state','preview','quality','error'],includeResult:true,includePose:false});
 bindGlobal();chooseDock('view');
 const q=await controller.waitForQuality();lastQuality=q;await updateViewport(q.result,false,q.revision);inspector.update({assemblyResult:q.result,revision:q.revision});
 $('init-status').hidden=true;$('parameter-count').textContent=ids.length+' IDS';$('view-status').textContent='Clay preview · Engineering review';setTopState(controller.getState());
 window.__HS={ready:true,controller,viewport,catalog,v2Bundle,assembly,getLastQuality:()=>lastQuality,getLastExport:()=>lastExportInfo,loadMs:performance.now()-started};
}catch(e){console.error(e);setNotice('Initialization failed：'+e.message,true);$('runtime-status').textContent='Cannot start';window.__HS={ready:false,error:e.message,stack:e.stack};}
