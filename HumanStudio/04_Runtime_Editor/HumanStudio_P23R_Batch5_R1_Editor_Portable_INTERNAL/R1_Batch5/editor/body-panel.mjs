/** Registry-driven Body Lab sidebar. This file only edits through the real editor controller. */
function el(doc,tag,attrs={},text){
 const x=doc.createElement(tag);
 for(const [k,v] of Object.entries(attrs)){
  if(v===undefined||v===null)continue;
  if(k==='class')x.className=v;
  else if(k==='dataset')Object.assign(x.dataset,v);
  else if(k==='checked'||k==='disabled')x[k]=Boolean(v);
  else x.setAttribute(k,String(v));
 }
 if(text!==undefined)x.textContent=text;
 return x;
}
const fmt=(v,n=2)=>Number.isFinite(v)?v.toFixed(n):'—';
const idsOf=(controller,registry)=>controller.ids??Object.keys(registry);
const groupNames=['Overall proportions','Neck and shoulders','Rib cage','Chest soft tissue','Waist and abdomen','Pelvis','Gluteal soft tissue','Arms','Lower limbs','Legs','Hands','Feet'];
const presetZh={Tall_Narrow:'High-choice·A narrow shoulder.',Short_Wide:'Shorty.·Wide shoulder.',LongLeg_ShortTorso:'Long legs.·Short torso.',ShortLeg_LongTorso:'Short legs.·Long torso.',WidePelvis_SmallWaist:'Wide pelvis.·Tiny waist.',StrongThigh_LongLeg:'Long legs.·- A strong leg.',WideRibs_FullBust:'Blanket·Full breasts.',BroadShoulder_LongArm:'Wide shoulder.·Long arms.',LeanRunner:'Skinny sports.',CompactAthlete:'Hardly Skinned',LongTorso_AthleticHip:'Long torso.·A stylish hip.',SlimShoulder_DeepRib:'A narrow shoulder.·Blanket'};
export function mountBodyPanel(container,controller,{registry=controller.registry,builtinPresets=controller.builtinPresets??{}}={}){
 if(!container||!controller?.getState||!registry)throw new Error('Body Lab requires a registry and live controller');
 const doc=container.ownerDocument;
 const ids=[...idsOf(controller,registry)];if(!ids.length)throw new Error('Empty Body Lab registry');
 const rows=new Map(),groups=new Map(),summaryMetrics=new Map();
 let currentGroup='all',query='',advanced=true,activeOnly=false,activeDrag=null,disposed=false,busy=false,localError='';
 let lastRangeRevision=null,lastStateKey=null,lastFilterRevision=null;
 const sameValue=(a,b)=>Object.is(a,b);
 function textIf(node,value){if(node.textContent!==value)node.textContent=value;}
 function propIf(node,key,value){if(node[key]!==value)node[key]=value;}
 function attrIf(node,key,value){const next=String(value);if(node.getAttribute(key)!==next)node.setAttribute(key,next);}
 const root=el(doc,'section',{class:'hs-body-panel','aria-label':'Body Parameter Editor','data-testid':'body-panel'});
 const head=el(doc,'header',{class:'hs-body-panel__header'});
 const over=el(doc,'div',{class:'hs-body-eyebrow'},'HUMAN STUDIO / BODY LAB');
 const title=el(doc,'div',{class:'hs-body-title'});
 title.append(el(doc,'h2',{},'Human parameters'),el(doc,'span',{class:'hs-body-count','data-testid':'parameter-count'},String(ids.length)+' Item'));
 const caption=el(doc,'p',{class:'hs-body-subtitle'},'Based on standard body master · Actual 3D geometry');
 head.append(over,title,caption);root.append(head);
 const controls=el(doc,'div',{class:'hs-body-tools'});
 const searchWrap=el(doc,'div',{class:'hs-body-search'});
 searchWrap.append(el(doc,'span',{'aria-hidden':'true'},'⌕'));
 const search=el(doc,'input',{type:'search',placeholder:'Search parameters, regions or English names','aria-label':'Search Parameters','data-testid':'parameter-search',autocomplete:'off'});
 searchWrap.append(search);controls.append(searchWrap);
 const toolbar=el(doc,'div',{class:'hs-body-actions'});
 const button=(s,test,onClick,extra={})=>{
  const b=el(doc,'button',{type:'button','data-testid':test,...extra},s);
  b.addEventListener('click',event=>{event.preventDefault();onClick(event);});return b;
 };
 const undo=button('↶ Undo','undo',()=>act(()=>controller.undo()));
 const redo=button('↷ Redo','redo',()=>act(()=>controller.redo()));
 const reset=button('Reset All','reset-all',()=>act(()=>controller.reset()),{class:'hs-body-reset'});
 toolbar.append(undo,redo,reset);controls.append(toolbar);
 const opts=el(doc,'div',{class:'hs-body-options'});
 function checkbox(label,test,checked,onChange){
  const l=el(doc,'label',{class:'hs-body-toggle'}),input=el(doc,'input',{type:'checkbox',checked,'data-testid':test});
  input.addEventListener('change',()=>onChange(input.checked));l.append(input,el(doc,'span',{},label));return {l,input};
 }
 const sym=checkbox('Left- and--','symmetry-toggle',true,v=>act(()=>controller.setSymmetry(v)));
 const adv=checkbox('Advanced Parameters','advanced-toggle',true,v=>{advanced=v;filter();});
 const mod=checkbox('Only modified','modified-toggle',false,v=>{activeOnly=v;filter();});
 opts.append(sym.l,adv.l,mod.l);controls.append(opts);
 const symHelp=el(doc,'p',{class:'hs-body-help'},'Edit when closing the left and right connection 34 Single-sided offsets; must be offset to zero before reconnection。');
 controls.append(symHelp);
 const preset=el(doc,'div',{class:'hs-body-preset'});
 const presetSel=el(doc,'select',{'data-testid':'preset-select','aria-label':'Body preset'});
 presetSel.append(el(doc,'option',{value:''},'Select Preset Type'));
 for(const p of Object.keys(builtinPresets))presetSel.append(el(doc,'option',{value:p},presetZh[p]??p));
 presetSel.addEventListener('change',()=>{const name=presetSel.value;if(name){presetSel.value='';act(()=>controller.loadBuiltin(name));}});
 const save=button('Export JSON','preset-save',()=>act(async()=>{
  const payload=await controller.exportPreset();
  const b=new Blob([JSON.stringify(payload,null,2)+'\n'],{type:'application/json'});
  const url=URL.createObjectURL(b),a=el(doc,'a',{href:url,download:'human-studio-body-preset.json'});doc.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),2000);
 }));
 const file=el(doc,'input',{type:'file',accept:'.json,application/json',hidden:'','data-testid':'preset-file'});
 const load=button('Import JSON','preset-load',()=>file.click());
 file.addEventListener('change',()=>{const f=file.files?.[0];if(f)act(async()=>controller.loadPreset(await f.text()));file.value='';});
 preset.append(presetSel,el(doc,'div',{class:'hs-body-file-actions'}));preset.lastChild.append(save,load,file);
 const randomRow=el(doc,'div',{class:'hs-body-random'});
 const seed=el(doc,'input',{type:'number',min:0,max:2147483647,step:1,value:225703,inputmode:'numeric','aria-label':'Random Feed','data-testid':'random-seed'});
 const random=button('Generate random shapes','randomize',()=>{const n=Number(seed.value);if(seed.value.trim()===''||!Number.isInteger(n)||n<0||n>2147483647){localError='Random Feeds should read 0 to 2147483647 Integer。';update();return;}act(()=>controller.randomize(n));});
 randomRow.append(el(doc,'label',{},'Feeds'),seed,random);preset.append(randomRow);
 controls.append(preset);
 const error=el(doc,'p',{class:'hs-body-conflict',role:'alert','aria-live':'assertive','data-testid':'parameter-conflicts',hidden:''});
 controls.append(error);root.append(controls);
 const metrics=el(doc,'section',{class:'hs-body-overview','aria-label':'Current Actual Measurement','data-testid':'measurement-summary'});
 const metricsTitle=el(doc,'div',{class:'hs-body-overview-title'},'Current Actual Measurement');
 const metricsGrid=el(doc,'div',{class:'hs-body-metric-grid'});
 for(const [key,label] of [['height','Height'],['shoulder_width','Shoulder Width'],['waist_circ','Waist Girth'],['hip_circ','Hip circumference']]){
  // Use existing measured surface outputs only; unavailable values appear as —.
  const card=el(doc,'div',{class:'hs-body-metric'});const value=el(doc,'strong',{'data-metric':key},'—');
  card.append(el(doc,'span',{},label),value);metricsGrid.append(card);summaryMetrics.set(key,value);
 }
 metrics.append(metricsTitle,metricsGrid);root.append(metrics);
 const catBar=el(doc,'nav',{class:'hs-body-category','aria-label':'Parameter Category'});
 const filterBar=el(doc,'div',{class:'hs-body-category-row'});
 const categorySelect=el(doc,'select',{'aria-label':'Select Body Area','data-testid':'region-filter'});
 categorySelect.append(el(doc,'option',{value:'all'},'All regions'));
 const allGroups=[...new Set(ids.map(k=>registry[k].group??'Other'))].sort((a,b)=>(groupNames.indexOf(a)<0?99:groupNames.indexOf(a))-(groupNames.indexOf(b)<0?99:groupNames.indexOf(b)));
 for(const name of allGroups)categorySelect.append(el(doc,'option',{value:name},name));
 categorySelect.addEventListener('change',()=>{currentGroup=categorySelect.value;filter();});
 const visibleCount=el(doc,'span',{class:'hs-body-visible','data-testid':'visible-count'},'');
 filterBar.append(categorySelect,visibleCount);catBar.append(filterBar);root.append(catBar);
 const scroll=el(doc,'div',{class:'hs-body-groups','data-testid':'parameter-groups'});
 for(const [i,name] of allGroups.entries()){
  const details=el(doc,'details',{class:'hs-body-group','data-group':name});details.open=i===0;
  const summary=el(doc,'summary',{class:'hs-body-group-summary'});
  const groupLabel=el(doc,'span',{},name),groupCount=el(doc,'small',{},'');
  summary.append(groupLabel,groupCount);details.append(summary);
  const body=el(doc,'div',{class:'hs-body-group-body'});
  const regionReset=button('Reset Area','reset-region-'+i,()=>act(()=>controller.resetRegion(ids.filter(id=>(registry[id].group??'Other')===name))),{class:'hs-body-region-reset','data-region':name,'aria-label':'Reset Area '+name});
  body.append(regionReset);details.append(body);scroll.append(details);groups.set(name,{details,body,count:groupCount});
 }
 for(const key of ids){
  const spec=registry[key];if(!spec)throw new Error('Parameter absent from registry: '+key);
  const group=groups.get(spec.group??'Other'),row=el(doc,'article',{class:'hs-body-param','data-param':key,'data-testid':'parameter-row','data-advanced':spec.advanced?'true':'false','data-side':spec.side??''});
  const top=el(doc,'div',{class:'hs-body-param-head'});
  const label=el(doc,'label',{for:'hs-body-slider-'+key,class:'hs-body-param-label'},spec.zh??spec.en??key);
  label.title=spec.en??key;
  const tiny=el(doc,'span',{class:'hs-body-type-note'},spec.parent?'Single side':spec.metric?'Actual':'Shape');
  const singleReset=button('↺','reset-'+key,()=>act(()=>controller.reset(key)),{class:'hs-body-one-reset','aria-label':'Reset '+(spec.zh??key),title:'Reset this parameter'});
  top.append(label,tiny,singleReset);row.append(top);
  const track=el(doc,'div',{class:'hs-body-param-track'});
  const slider=el(doc,'input',{id:'hs-body-slider-'+key,type:'range',min:-1,max:1,step:.01,value:0,'data-testid':'slider-'+key,'aria-label':(spec.zh??key)+' Normalize Slider'});
  const numeric=el(doc,'input',{type:'number',min:-1,max:1,step:.01,value:0,'inputmode':'decimal','data-testid':'value-'+key,'aria-label':(spec.zh??key)+' Normalization'});
  track.append(slider,numeric);row.append(track);
  const ranges=el(doc,'div',{class:'hs-body-ranges','data-testid':'range-'+key});row.append(ranges);
  let measure=null,target=null;
  if(spec.metric){
   const measured=el(doc,'div',{class:'hs-body-measured'});
   measure=el(doc,'span',{'data-testid':'current-'+key},'Current — cm');
   const targetWrap=el(doc,'div',{class:'hs-body-target'});
   target=el(doc,'input',{type:'number',step:'any',min:0,inputmode:'decimal',placeholder:'Target centimetre','aria-label':(spec.zh??key)+' Target centimetre','data-testid':'target-'+key});
   const targetGo=button('Set','solve-'+key,()=>solveInput(),{'aria-label':'Set by centimetre '+(spec.zh??key)});
   targetWrap.append(target,el(doc,'span',{},'cm'),targetGo);measured.append(measure,targetWrap);row.append(measured);
   const solveInput=()=>{if(target.value.trim()==='')return;const v=Number(target.value);if(!(Number.isFinite(v)&&v>0)){localError='Target size must be positive.。';update();return;}
     return act(async()=>{await controller.solveTargets({[key]:v},{unit:'cm'});target.value='';});};
   target.addEventListener('keydown',event=>{if(event.key==='Enter'){event.preventDefault();solveInput();}});
  }
  if(spec.definition){
   const definition=el(doc,'details',{class:'hs-body-definition'});definition.append(el(doc,'summary',{},'Parameter Description'),el(doc,'p',{},spec.definition));row.append(definition);
  }
  function finishDrag(cancel=false){if(activeDrag===key){activeDrag=null;act(()=>cancel?controller.cancelDrag():controller.endDrag());}}
  slider.addEventListener('pointerdown',()=>{if(activeDrag!==key){activeDrag=key;act(()=>controller.beginDrag());}});
  slider.addEventListener('input',()=>act(()=>controller.set(key,Number(slider.value))));
  slider.addEventListener('change',()=>finishDrag(false));
  slider.addEventListener('pointerup',()=>finishDrag(false));
  slider.addEventListener('pointercancel',()=>finishDrag(true));
  slider.addEventListener('lostpointercapture',()=>finishDrag(false));
  slider.addEventListener('keydown',event=>{if(event.key==='Escape'){finishDrag(true);update();}});
  numeric.addEventListener('change',()=>{if(numeric.value===''){update(controller.getState(),true);return;}act(()=>controller.set(key,Number(numeric.value)));});
  numeric.addEventListener('keydown',event=>{if(event.key==='Enter'){numeric.blur();}});
  group.body.append(row);rows.set(key,{row,slider,numeric,ranges,measure,target,reset:singleReset,spec,searchText:[key,spec.zh,spec.en,spec.group,...(spec.regions??[])].join(' ').toLowerCase(),lastVal:null,lastRanges:null,lastDisabled:null});
 }
 root.append(scroll);
 const empty=el(doc,'p',{class:'hs-body-empty','data-testid':'no-parameters',hidden:''},'No eligible parameter. Try other keywords or enable advanced parameters。');root.append(empty);
 container.replaceChildren(root);
 search.addEventListener('input',()=>{query=search.value.trim().toLowerCase();filter();});
 function filter(state=controller.getState()){
  if(disposed)return;lastFilterRevision=state.revision;let count=0;const counts=new Map();
  for(const [key,{row,spec,searchText:text}] of rows){
   const show=(currentGroup==='all'||(spec.group??'Other')===currentGroup)&&(!query||text.includes(query))&&(advanced||!spec.advanced)&&(!activeOnly||Number(state.sliders[key]??0)!==0);
   propIf(row,'hidden',!show);
   if(show){count++;const g=spec.group??'Other';counts.set(g,(counts.get(g)??0)+1);}
  }
  for(const [name,g] of groups){
   const n=counts.get(name)??0;propIf(g.details,'hidden',!n);textIf(g.count,n+' Item');
   if(n&&(query||currentGroup!=='all'||activeOnly))g.details.open=true;
  }
  textIf(visibleCount,'Show '+count+' / '+ids.length);propIf(empty,'hidden',!!count);
 }
 async function act(fn){
  if(disposed)return;localError='';
  try{
   const result=fn();
   if(result&&typeof result.then==='function'){
    busy=true;update();
    try{await result;}finally{busy=false;}
   }
  }catch(e){localError=e?.message??String(e);}
  update();
 }
 function update(state=controller.getState(),force=false){
  if(disposed)return;
  const sliders=state.sliders??{};
  const msg=localError||(typeof state.error==='string'?state.error:state.error?.message)||'';
  // Same revision/phase/controls means a duplicate call after the synchronous
  // state event. Avoid repeating 92 range computations and DOM mutations.
  const stateKey=[state.revision,state.quality,state.pending,state.symmetryLocked,state.canUndo,state.canRedo,state.dragging,state.busy,busy,msg].join('|');
  if(!force&&stateKey===lastStateKey)return;
  lastStateKey=stateKey;
  const updateRanges=state.revision!==lastRangeRevision;
  if(updateRanges)lastRangeRevision=state.revision;
  propIf(undo,'disabled',!state.canUndo||busy);propIf(redo,'disabled',!state.canRedo||busy);
  propIf(sym.input,'checked',!!state.symmetryLocked);
  propIf(reset,'disabled',busy);propIf(random,'disabled',busy);
  propIf(error,'hidden',!msg);textIf(error,msg);
  if(root.dataset.pending!==String(!!state.pending||busy))root.dataset.pending=String(!!state.pending||busy);
  const m=state.measurements??{};
  for(const [key,value] of summaryMetrics){
   const v=m[key];textIf(value,Number.isFinite(v)?fmt(v*100,1)+' cm':'—');
  }
  for(const [key,r] of rows){
   const val=Number(sliders[key]??r.spec.default??0);
   const disabled=Boolean(state.symmetryLocked&&r.spec.parent);
   if(r.lastDisabled!==disabled){r.row.classList.toggle('is-locked',disabled);r.lastDisabled=disabled;}
   propIf(r.slider,'disabled',disabled||busy);propIf(r.numeric,'disabled',disabled||busy);propIf(r.reset,'disabled',disabled||busy);
   const valueChanged=!sameValue(r.lastVal,val);
   if(valueChanged){r.row.classList.toggle('is-active',val!==0);r.lastVal=val;}
   if(updateRanges||!r.lastRanges){
    const ranges=controller.rangeFor(key),[h0,h1]=ranges.hard,[s0,s1]=ranges.soft,[c0,c1]=ranges.conditional;
    const rangeKey=[h0,h1,s0,s1,c0,c1].join('|');
    if(rangeKey!==r.lastRanges){
     r.lastRanges=rangeKey;
     attrIf(r.slider,'min',h0);attrIf(r.slider,'max',h1);attrIf(r.numeric,'min',h0);attrIf(r.numeric,'max',h1);
     const pc=x=>100*(Math.max(h0,Math.min(h1,x))-h0)/(h1-h0);
     const softLo=Math.min(c1,Math.max(c0,s0)),softHi=Math.min(c1,Math.max(c0,s1));
     r.slider.style.setProperty('--soft-lo',pc(softLo)+'%');r.slider.style.setProperty('--soft-hi',pc(softHi)+'%');
     r.slider.style.setProperty('--cond-lo',pc(c0)+'%');r.slider.style.setProperty('--cond-hi',pc(c1)+'%');
     textIf(r.ranges,'Recommendations '+fmt(s0)+'～'+fmt(s1)+' · Available '+fmt(c0)+'～'+fmt(c1)+' · Hard Limit '+fmt(h0)+'～'+fmt(h1));
     r.ranges.title='Hard Range '+fmt(h0)+' ～ '+fmt(h1)+'；Actual scope of conditions updated with other parameters';
     r.ranges.dataset.hard=fmt(h0)+' / '+fmt(h1);r.ranges.dataset.conditional=fmt(c0)+' / '+fmt(c1);
    }
   }
   // Respect native range quantization and focus. On rejection restore prior
   // value even if revision did not move; never leave an invalid field visible.
   if(valueChanged||msg||force)r.slider.value=String(val);
   if(doc.activeElement!==r.numeric||msg)propIf(r.numeric,'value',fmt(val,3));
   if(r.measure){
    const z=m[r.spec.metric];textIf(r.measure,Number.isFinite(z)?'Current '+fmt(z*100,2)+' cm':(state.pending?'Measuring update…':'Current — cm'));
    propIf(r.target,'disabled',busy);
   }
  }
  if(lastFilterRevision===null||activeOnly&&lastFilterRevision!==state.revision)filter(state);
 }
 const unsubscribe=controller.subscribe?.(e=>update(e.state),{types:['state','quality','error'],includeResult:false,includePose:false});
 update();
 return Object.freeze({root,refresh:()=>update(controller.getState(),true),dispose(){disposed=true;unsubscribe?.();if(activeDrag!==null){try{controller.cancelDrag();}catch{}}root.remove();}});
}
