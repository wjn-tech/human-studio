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
 $('quality-status').textContent=state.pending?'正在计算高质量法线/测量…':state.error?'输入被拒绝，保留上次有效状态':'当前数据已同步';
}
function rawPose(x){if(!x?.components)return x;const b=x.components.body.geometry;return {v:b.positions,h:x.headOffsetLegacyM,normals:b.normals,cornerNormals:b.cornerNormals,nails:Object.fromEntries(x.components.nails.components.map(n=>[n.id,n.geometry.positions])),topologySignature:b.signature};}
async function updateViewport(result,preview=false,revision=null){
 if(!result)return;
 try{await viewport.update(result,{preview,revision});}catch(e){console.error('View update:',e);toast('视口更新失败：'+e.message,true);}
}
function chooseDock(name){$('workbench').dataset.dock=name;$all('[data-dock]').filter(el=>el.tagName==='BUTTON').forEach(b=>b.classList.toggle('is-active',b.dataset.dock===name));if(name==='view')viewport?.resize?.();}
function lab(name){
 $all('[data-lab]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.lab===name)));
 $('body-panel').hidden=name!=='body';$('module-placeholder').hidden=name==='body';
 if(name!=='body'){
   const title={face:'Face Lab · 面部',pose:'Pose Lab · 姿态',hair:'Hair Lab · 毛发',clothing:'Clothing Lab · 服装'}[name]??name;
   const text={face:'P2.3R Batch4 V2 头颈、眼球、眼睑、眉睫、鼻腔及口腔实际组件已加载。当前仅静态整合；面部参数、表情和骨骼尚未开发。',pose:'骨架与蒙皮接口已登记，当前没有正式生产骨骼，不执行动画。',hair:'导线编辑、头皮锚点与毛发模拟接口已声明；尚未绑定可用毛发模块。',clothing:'裁片、缝边、适配及模拟接口已声明；当前不生成正式服装。'}[name];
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
 $all('[data-mode]').forEach(b=>b.addEventListener('click',async()=>{try{await viewport.setMode(b.dataset.mode==='skin'?'realistic':b.dataset.mode);$all('[data-mode]').forEach(z=>z.classList.toggle('is-active',z===b));$('view-status').textContent=b.dataset.mode==='skin'?'身体原图贴图 / V2 区域皮肤与实际虹膜 · 实时 PBR 近似':b.dataset.mode==='wire'?'真实多边形边线':'灰模 · 工程审片';}catch(e){toast(e,true);}}));
 $('view-fit').addEventListener('click',()=>viewport.fit());
 function visibility(){viewport.setVisibility({head:$('show-head').checked,nails:$('show-nails').checked});viewport.setCoverage($('show-coverage').checked);}
 ['show-head','show-nails','show-coverage'].forEach(id=>$(id).addEventListener('change',visibility));
 $('export').addEventListener('click',()=>{$('export-status').textContent='';$('export-dialog').showModal();});
 $('export-close').addEventListener('click',()=>$('export-dialog').close());
 async function doExport(part){
  const out=$('export-status');out.textContent='等待当前精确形态…';$('export-body').disabled=$('export-head').disabled=$('export-full').disabled=true;
  try{const q=await controller.waitForQuality();out.textContent='正在生成 '+(part==='body'?'身体':part==='full'?'完整 V2 静态组件':'独立 V2 头部')+' GLB…';lastExportInfo=await exportCurrent(q.result,{part,v2Bundle,bodyTextures:catalog.describe('body.textures.p23m'),bodyAssetRoot:BUNDLE,parameters:controller.getState().sliders,revision:q.revision,download:true,isCurrent:()=>controller.getState().revision===q.revision});out.textContent='已生成内部静态 GLB。';toast('导出成功：'+part+' GLB');}
  catch(e){out.textContent='导出失败：'+e.message;toast(e,true);}
  finally{$('export-body').disabled=$('export-head').disabled=$('export-full').disabled=false;}
 }
 $('export-full').addEventListener('click',()=>doExport('full'));$('export-body').addEventListener('click',()=>doExport('body'));$('export-head').addEventListener('click',()=>doExport('head'));
 document.addEventListener('keydown',e=>{if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='z'&&!['INPUT','TEXTAREA'].includes(document.activeElement?.tagName)){e.preventDefault();try{e.shiftKey?controller.redo():controller.undo();}catch(x){toast(x,true);}}});
}
try{
 const started=performance.now();setNotice('正在校验原始 R1 身体及最终 V2 独立组件…');
 [catalog,v2Bundle]=await Promise.all([loadBrowserComponentCatalog(BUNDLE),loadBrowserV2Bundle('/V2_assets/v2_bundle/')]);
 setNotice('已验证原始资产 · 正在启动 92 项原生参数…');
 const model=await createBrowserBodyRuntime('/R1_Batch3/');
 assembly=await createIntegratedV2Assembly({catalog,bodyRuntime:model,v2Bundle});
 let workerClient=null;try{workerClient=createWorkerClient();}catch(e){console.warn('Worker unavailable, exact main-thread fallback',e);}
 controller=await createEditorController({assembly,workerClient});
 setNotice('生成真实视口与测量控件…');
 viewport=await createViewport({container:$('viewport'),model,headSource:assembly.actors().get('v2.head').geometry,v2Actors:assembly.actors(),v2Bundle,nailSources:catalog.meshes('body.nails.v14'),bodyTextures:catalog.describe('body.textures.p23m'),assetRoot:BUNDLE});
 $('viewport').querySelector('.viewport-loading')?.remove();
 bodyPanel=mountBodyPanel($('body-panel'),controller,{registry,builtinPresets});
 inspector=mountInspector($('inspector'),controller);
 controller.subscribe(e=>{
  const s=e.state??controller.getState();setTopState(s);
  if(e.type==='preview')updateViewport(e.result,true,e.revision);
  if(e.type==='quality'){lastQuality={result:e.result,revision:e.revision};updateViewport(e.result,false,e.revision);setTopState(controller.getState());}
  if(e.type==='error')toast(e.message??s.error??'参数未通过约束',true);
 },{types:['state','preview','quality','error'],includeResult:true,includePose:false});
 bindGlobal();chooseDock('view');
 const q=await controller.waitForQuality();lastQuality=q;await updateViewport(q.result,false,q.revision);inspector.update({assemblyResult:q.result,revision:q.revision});
 $('init-status').hidden=true;$('parameter-count').textContent=ids.length+' IDS';$('view-status').textContent='灰模 · 工程审片';setTopState(controller.getState());
 window.__HS={ready:true,controller,viewport,catalog,v2Bundle,assembly,getLastQuality:()=>lastQuality,getLastExport:()=>lastExportInfo,loadMs:performance.now()-started};
}catch(e){console.error(e);setNotice('初始化失败：'+e.message,true);$('runtime-status').textContent='无法启动';window.__HS={ready:false,error:e.message,stack:e.stack};}
