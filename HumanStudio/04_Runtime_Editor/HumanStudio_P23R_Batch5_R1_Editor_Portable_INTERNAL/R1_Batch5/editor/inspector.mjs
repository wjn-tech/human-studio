// Human Studio R1/B5: functional inspector for authoritative measurements and
// deliberately unbound future modules. No third-party UI/runtime dependency.
const groups={
 'Overall to ratio':[
 ['height','Height'],['head_ratio','Head-to-height count'],['armspan','Arm span'],['body_width','Body width'],['body_depth','Body thickness'],
 ['torso_length','Torso Length'],['leg_length','Leg Length'],['arm_length','Arm Length'],
 ['shoulder_waist_ratio','Size of shoulder and waist'],['waist_hip_ratio','Ass-peech comparison'],['leg_height_ratio','Legs long/height'],
 ['armspan_height_ratio','Arms stretch/height'],['torso_height_ratio','Body/ height']],
 'The neck and the chest.':[
 ['neck_circ','Neck circumference'],['neck_length','Neck Length'],['neck_width','neck width'],['neck_depth','- My neck.'],['neck_width_depth_ratio','Crucinature ratio'],
 ['shoulder_width','Shoulder Width'],['shoulder_slope','Shoulder Inclination'],['shoulder_slope_left','Shoulder Inclination · Left'],['shoulder_slope_right','Shoulder Inclination · Right'],
 ['chest_circ','Bust circumference'],['underbust_circ','Underbust circumference'],['rib_width','Blanket'],['rib_depth','Blankets.'],['rib_width_depth_ratio','Large breast profile ratio'],
 ['rib_length','Rib Cage Length'],['rib_length_left','Rib Cage Length · Left'],['rib_length_right','Rib Cage Length · Right']],
 'The belly and the pelvis.':[['waist_circ','Waist Girth'],['waist_width','Waist Width'],['hip_circ','Hip circumference'],['pelvis_width','Bone wide.'],['pelvis_depth','Bone thick.']],
 'Arms and hands.':[],
 'Legs and feet.':[]
}
function appendLR(group,key,label){groups[group].push([key,label],[key+'_left',label+' · Left'],[key+'_right',label+' · Right'])}
for(const [k,label] of [['arm_length','Arm Length'],['upper_arm_length','Long upper arm.'],['forearm_length','Long forearms.'],['upper_arm_circ','Upper-arm circumference'],['forearm_circ','Forearm circumference'],['hand_length','Hand length'],['palm_length','Long palms.'],['palm_width','Hands wide.']])appendLR('Arms and hands.',k,label)
groups['Arms and hands.'].push(['upper_forearm_ratio','Upper arm/forearms length ratio'])
for(const [k,label] of [['thigh_length','Long legs.'],['calf_length','Long legs.'],['thigh_circ','Thigh Girth'],['calf_circ','Calf Girth'],['foot_length','Foot Length'],['foot_width','Foot breadth'],['forefoot_width','Front-foot palm wide.']])appendLR('Legs and feet.',k,label)
groups['Legs and feet.'].push(['thigh_calf_ratio','Legs/Locks length ratio'])
// arm_length is listed in whole body once and not counted twice.
groups['Arms and hands.']=groups['Arms and hands.'].filter(([k])=>k!=='arm_length')
export const METRICS=Object.freeze(Object.entries(groups).flatMap(([group,rows])=>rows.map(([id,label])=>Object.freeze({id,label,group,kind:id.includes('_ratio')?'ratio':id.startsWith('shoulder_slope')?'angle':'length'}))))
export function formatMetric(id,val){
 if(!Number.isFinite(val))return 'Not measured'
 const kind=METRICS.find(x=>x.id===id)?.kind??'length'
 if(kind==='ratio')return val.toFixed(3)+(id==='head_ratio'?' : 1':'')
 if(kind==='angle')return (val*180/Math.PI).toFixed(2)+'°'
 return (val*100).toFixed(2)+' cm'
}
export const BODY_SIGNATURE='4ed7f336dfc2ead62942bc4b8409ace649f1ccfd2c03d9d71219080ce53c685a'
export const HEAD_SIGNATURE='a72874d42279a14406eeb39f4dc893227436410054674788300fd745b436edc8'
const count=(arr)=>arr?.length??0
const fin=arr=>!!arr&&typeof arr.every==='function'&&arr.every(Number.isFinite)
const eq=(a,b)=>!!a&&!!b&&a.length===b.length&&a.every((x,i)=>x===b[i])
function topologyValid(g,signature,nverts,nfaces,ntri){
 if(!g||g.signature!==signature||g.vertexCount!==nverts||g.faceCount!==nfaces||count(g.positions)!==3*nverts||count(g.faceCounts)!==nfaces||count(g.triangles)!==ntri*3||!fin(g.positions))return false
 if(!g.cornerIndices||!g.faceCounts||!g.uv||g.cornerCount!==g.cornerIndices.length||g.uv.length!==g.cornerCount*2)return false
 let corners=0
 for(const n of g.faceCounts){if(n<3||!Number.isInteger(n))return false;corners+=n}
 return corners===g.cornerCount&&g.triangles.every(i=>Number.isInteger(i)&&i>=0&&i<nverts)&&g.cornerIndices.every(i=>Number.isInteger(i)&&i>=0&&i<nverts)&&fin(g.uv)
}
export function validateAssembly(assembly,baseline=null){
 const checks=[]
 const add=(id,label,ok,detail)=>checks.push({id,label,ok:ok===true,detail})
 if(!assembly?.components?.body?.geometry||!assembly.components.head?.localGeometry){
  add('missing','Current Geometric Data',false,'The true component calculation has not been completed');return {passed:false,checks,scope:'Basic inspection; not production acceptance'}
 }
 const b=assembly.components.body.geometry,h=assembly.components.head.localGeometry
 add('body-topology','Body sprawl and coordinates.',topologyValid(b,BODY_SIGNATURE,43642,54627,86988),'Freezing Body：43,642 Top Point · 54,627 Noodles. · 86,988 triangles;checking signatures, counting, indexing, limited values')
 add('head-topology','V2 Independent head',topologyValid(h,HEAD_SIGNATURE,19740,19710,38882),'19,740 Top Point · 19,710 Noodles. · 38,882 triangles;this version is still a candidate header')
 if(baseline?.body&&baseline?.head){
  const same=(g,r)=>eq(g.triangles,r.triangles)&&eq(g.faceCounts,r.faceCounts)&&eq(g.cornerIndices,r.cornerIndices)&&eq(g.uv,r.uv)
  add('frozen-buffers','Connections and UV Contrast',same(b,baseline.body)&&same(h,baseline.head),'Compare item by item neutral freeze reference, unmodified／UV')
  add('head-local','V2 Local geometry maintains',eq(h.positions,baseline.head.positions),'Check Item-by-Project V2 Local coordinates are not altered by body parameters')
 }else{
  add('baseline-unavailable','Connections and UV Contrast',false,'No credible neutral benchmark, no item-by-item control declared')
 }
 const world=assembly.components.head.worldPositions,z=assembly.headOffsetLegacyM
 let max=Infinity
 if(fin(world)&&world.length===h.positions.length&&Number.isFinite(z)){
  max=0;for(let i=0;i<world.length;i++)max=Math.max(max,Math.abs(world[i]-h.positions[i]-(i%3===2?z:0)))
 }
 add('head-translation','V2 Head-hardness automatic movement',max<=1e-8,Number.isFinite(max)?'Maximum position deviation '+(max*1000).toFixed(6)+' mm':'Missing active rigidity transformation')
 const rim=assembly.neck?.bodyRimDiagnostics
 const rd=rim?.maxDeviationM,ha=rim?.hAgreementErrorM
 add('legacy-rim','Old body neck rings synchronized',Number.isFinite(rd)&&Number.isFinite(ha)&&rd<=1e-8&&ha<=1e-8,Number.isFinite(rd)&&Number.isFinite(ha)?'294 Rings: rigid deviations '+(rd*1000).toFixed(6)+' mm；Aligning Offset '+(ha*1000).toFixed(6)+' mm':'Lack of actual cervical diagnosis')
 const nails=assembly.components.nails?.components
 add('nails','Nail and toenails components',Array.isArray(nails)&&nails.length===20&&nails.every(x=>fin(x.geometry?.positions)),'20 Independent nail plates: only current components and finite coordinates checked')
 const m=assembly.measurements
 add('metrics','Measurement results',!!m&&METRICS.every(x=>Object.hasOwn(m,x.id)&&Number.isFinite(m[x.id])),'81 Actual SI All measured with limited values; no data measured without filling in')
 const gap=assembly.neck?.gaps?.after?.bodyToHeadMapped?.maxMm
 return {passed:checks.every(x=>x.ok),checks,scope:'Basic operational inspection: does not cover complete intersection, joint deformation, collision, acceptance of human art or commercial publication',neckGapMM:gap??null,joined:false,productionReady:false}
}
const TAB_DETAILS={
 Face:{title:'Face and eyelids.',zh:'Face',items:[
  ['face.sculpt','Face sculpture','R0 Use of synthetic local form bases in 3 locations of autonomous head model positioning tests, not approved V2 Semantic Area and Identity Form。'],
  ['face.landmark.edit','Face Marker Point','R0 Local signpoint solver through a limited range; complete V2 Anatomically marked points data awaiting acceptance。'],
  ['eye.eyelid.follow','Keep your eyes on the trail.','R0 Just check the temporary eyeballs and the curved face, with the gap between the eyes. V2 Eyeball and eyelid contact to be completed.。']
 ],note:'V2 Faces only show independent static candidate geometry; no forced binding of old face morphology, old eyeballs or oral components。'},
 Pose:{title:'Bones and postures.',zh:'Posture',items:[
  ['skeleton.convert','Bones conversion.','R0 Interim studies rig 57→52 Bones, single elbow bends. Official bones, skin skins, and re-direction are not developed.。']
 ],note:'Current Display Standard T-Pose Static body; no capacity to produce bones or attitude editing available。'},
 Hair:{title:'Hair.',zh:'Hair.',items:[
  ['hair.curves.edit','Guide hair editor','R0 Run in real autonomous head model 480 Article guides、20,000 Following curve; formal headline data, contacts and legal asset distribution not completed。']
 ],note:'This historical algorithm is not a real-time hair function in the current editor。'},
 Clothing:{title:'Clothing and soft organization',zh:'Clothing',items:[
  ['clothing.pattern.edit','Two-dimensional cut.','R0 Run geometry of original two-part tailoring on the real body.。'],
  ['clothing.seam.edit','Suture.','R0 Suture pouncers, anchors and weld particles are verified, not dynamically dressed.。'],
  ['cloth.solve','Textile physics','R0 Native CPU Lack of detection reports Warp dependency;no complete NeDO/Warp Solver Authentication。'],
  ['physics.xpbd.solve','Soft Organization XPBD','Only the existing art weights and interfaces are maintained at this stage. There are no volume agents, dynamic contacts or physical solvers.。']
 ],note:'Non-advance formal development of clothing previews, dynamic fabrics, muscle and soft tissue simulations; no false functional buttons or medical findings。'}
}
export const MODULE_TABS=Object.freeze(TAB_DETAILS)
function el(tag,cls,txt){const x=document.createElement(tag);if(cls)x.className=cls;if(txt!==undefined)x.textContent=txt;return x}
function sectionTitle(s){return el('h3','hs-insp-title',s)}
function makeStatus(label,detail,kind='warning'){
 const b=el('div','hs-insp-status hs-insp-'+kind);b.append(el('strong','',label),el('p','',detail));return b
}
function metricEffective(values){return METRICS.filter(x=>Object.hasOwn(values??{},x.id)).length}
function getAssembly(state){return state?.assemblyResult??state?.result??state?.assembly??state?.pose??(state?.components?state:null)}
function valuesFrom(state){const a=getAssembly(state);return state?.measurements??a?.measurements??null}
function normalizeTab(tab){const t=String(tab??'Body').toLowerCase();return Object.keys(TAB_DETAILS).find(k=>k.toLowerCase()===t)??'Body'}
export function mountInspector(container,controller,options={}){
 let tab='Body',latest=null,filter='',group='All',validation=null,baseline=null,destroyed=false,unsubscribe=null
 const header=el('div','hs-insp-header')
 const title=el('h2','hs-insp-heading','Measurement and inspection'),muted=el('p','hs-insp-sub','Actual Geometry · Native SI')
 header.append(title,muted)
 const body=el('div','hs-insp-body')
 const root=el('div','hs-inspector');root.append(header,body);container.replaceChildren(root)
 function metricBody(){
  const fragment=document.createDocumentFragment()
  const controls=el('div','hs-insp-controls')
  const search=el('input','hs-insp-search');search.type='search';search.placeholder='Search size or English ID';search.setAttribute('aria-label','Search for measurements');search.value=filter
  const select=el('select','hs-insp-select');select.setAttribute('aria-label','Measure Classification')
  for(const k of ['All',...Object.keys(groups)]){const o=el('option','',k==='All'?'All measurement classifications':k);o.value=k;select.append(o)}select.value=group
  controls.append(search,select)
  const countNode=el('p','hs-insp-count'),results=el('div','hs-insp-results')
  const valueNodes=new Map();let visibleRows=[];
  function refresh(){
   const current=valuesFrom(latest);
   const countText=metricEffective(current)+' / 81 Real time measurements of the items · Show '+visibleRows.length+' Item';
   if(countNode.textContent!==countText)countNode.textContent=countText;
   for(const row of visibleRows){const node=valueNodes.get(row.id),text=current?formatMetric(row.id,current[row.id]):'Waiting for calculation';if(node.textContent!==text)node.textContent=text;}
  }
  function populate(){
   results.replaceChildren();valueNodes.clear()
   const q=filter.trim().toLowerCase(),rows=METRICS.filter(x=>(group==='All'||x.group===group)&&(!q||x.label.toLowerCase().includes(q)||x.id.toLowerCase().includes(q)))
   visibleRows=rows;let last=null
   for(const row of rows){
    if(row.group!==last){results.append(el('h4','hs-insp-group',row.group));last=row.group}
    const line=el('div','hs-insp-row');line.dataset.metricId=row.id
    const name=el('span','hs-insp-metric-label',row.label);name.title=row.id
    const value=el('output','hs-insp-value','Waiting for calculation');value.setAttribute('aria-label',row.label+' Measure');valueNodes.set(row.id,value)
    line.append(name,value);results.append(line)
   }
   if(!rows.length)results.append(el('p','hs-insp-sub','No match'))
   refresh()
  }
  search.addEventListener('input',()=>{filter=search.value;populate()})
  select.addEventListener('change',()=>{group=select.value;populate()})
  populate()
  fragment.append(controls,countNode,results)
  // Only update values, never re-create focused search/group inputs on each slider update.
  return {fragment,populate,refresh}
 }
 function warningText(){const gap=getAssembly(latest)?.neck?.gaps?.after?.bodyToHeadMapped?.maxMm;return Number.isFinite(gap)?gap.toFixed(2)+' mm':'About 15.30 mm（B4 Moderate measurement）'}
 function warnings(){
  const gapText=warningText()
  const box=el('div','hs-insp-warnings')
  box.append(sectionTitle('Project Status'),makeStatus('V2 The neck. · Not connected','Current max map distance：'+gapText+'。Head rigidity synchronized with body; no bridge, no automatic welding。'),makeStatus('V2 Material · Not yet moved','Rendering uses grey silt. Skin material reference retention; new head mass, details of legal/placed transfer and head-over continuity pending acceptance。'))
  return box
 }
 function validationBox(){
  const box=el('div','hs-insp-validation')
  box.append(sectionTitle('Geometric Check on Runtime'))
  const button=el('button','hs-insp-check','Check Current Geometry');button.type='button';button.dataset.action='validate-geometry'
  const report=el('div','hs-insp-report');button.disabled=!getAssembly(latest)
  function draw(){
   report.replaceChildren()
   if(!validation){report.append(el('p','hs-insp-sub','Verify actual expansion, coordinates limitations、V2 Independent local form, old body neck rings and measurements。'));return}
   report.append(makeStatus(validation.passed?'Basic check passed. · Non-final acceptance and inspection':'The basic check was not fully passed',validation.scope,validation.passed?'ok':'warning'))
   for(const c of validation.checks){const li=el('div','hs-insp-checkline');li.append(el('strong',c.ok?'hs-insp-good':'hs-insp-bad',(c.ok?'✓ ':'! ')+c.label),el('small','',c.detail));report.append(li)}
  }
  button.addEventListener('click',()=>{
   const exact=getAssembly(latest)
   validation=validateAssembly(exact,baseline)
   validation._assembly=exact
   if(exact&&controller?.checkQuality){
    // Original B3 quality gate is separate from frozen topology checks.
    try{
     const quick=controller.checkQuality()
     validation.quick=quick
     validation.passed=validation.passed&&quick.pass===true
     validation.checks.push({id:'quick-body',label:'Rapid static mass test of body',ok:quick.pass===true,detail:quick.scope??'Static Geometry Only'})
     if(Number.isFinite(quick.edgeLengthRatioP01))validation.checks.push({id:'quick-strain',label:'Longer and more complex.',ok:quick.possibleReversedTriangles===0&&quick.newDegenerateTriangles===0&&quick.edgeLengthRatioP01>=.62&&quick.edgeLengthRatioP99<=1.45,detail:'P01 / P99 '+quick.edgeLengthRatioP01.toFixed(3)+' / '+quick.edgeLengthRatioP99.toFixed(3)+'；New degradation '+quick.newDegenerateTriangles+'；Maybe flip '+quick.possibleReversedTriangles})
    }catch(e){
     validation.passed=false;validation.checks.push({id:'quick-body',label:'Rapid static mass test of body',ok:false,detail:String(e?.message??e)})
    }
   }
   draw()
  })
  draw();box.append(button,report);return {box,draw,button}
 }
 let live=null,warningNode=null,validator=null,lastWarningText=null
 function render(){
  title.textContent=tab==='Body'?'Measurement and inspection':TAB_DETAILS[tab].title
  muted.textContent=tab==='Body'?'Actual Geometry · Native SI':'Interface preset · Not achieved'
  body.replaceChildren();live=null;warningNode=null;validator=null;lastWarningText=warningText()
  if(tab==='Body'){
   live=metricBody();warningNode=warnings();validator=validationBox()
   // Important unresolved integration status is not hidden behind 81 metric rows.
   body.append(warningNode,validator.box,live.fragment)
  }else{
   const spec=TAB_DETAILS[tab];body.append(makeStatus('Interface preset / INTERFACE_ONLY',spec.note))
   for(const [id,label,note] of spec.items){
    const item=el('article','hs-insp-module');item.dataset.capability=id
    item.append(el('h3','',label),el('span','hs-insp-badge','Not achieved'),el('p','',note),el('small','',id))
    body.append(item)
   }
   warningNode=warnings();body.append(warningNode)
  }
 }
 function update(state){
  if(destroyed)return
  latest=state
  const a=getAssembly(latest)
  if(!baseline&&a?.components?.body?.geometry&&a?.components?.head?.localGeometry){
   // B3/B4 preserve immutable connectivity/UV in every pose; store original arrays
   // captured from first verified assembly, not a mutable renderer or user mesh.
   const freeze=g=>Object.fromEntries(['positions','triangles','faceCounts','cornerIndices','uv'].map(k=>[k,g[k]?.slice()]))
   baseline={body:freeze(a.components.body.geometry),head:freeze(a.components.head.localGeometry)}
  }
  const nextWarning=warningText();if(warningNode&&lastWarningText!==nextWarning){const w=warnings();warningNode.replaceWith(w);warningNode=w;lastWarningText=nextWarning}
  if(live)live.refresh();if(validator&&validator.button.disabled!==!a)validator.button.disabled=!a
  // A check describes the previous pose; invalidate once a new result arrives.
  if(validation&&validation._assembly!==a){validation=null;validator?.draw()}
 }
 // Wrap validation request freshness via last assembly reference.
 root.addEventListener('click',e=>{if(e.target?.dataset?.action==='validate-geometry'&&validation)validation._assembly=getAssembly(latest)})
 function setTab(t){const next=normalizeTab(t);if(next===tab)return;tab=next;render()}
 render()
 if(options.initialState)update(options.initialState)
 if(controller?.subscribe){
  // Listen to controller quality; never substitute stale preview metrics.
  unsubscribe=controller.subscribe(e=>{
   if(e.type==='quality')update({assemblyResult:e.result,measurements:e.state?.measurements??e.result?.measurements,revision:e.revision})
   else if(e.type==='state'){const old=getAssembly(latest);if(latest?.revision===e.revision&&((e.state?.measurements&&old)||(!old&&!valuesFrom(latest))))return;update({measurements:null,revision:e.revision})}
  },{types:['state','quality'],includePose:false})
  const q=controller.getQuality?.();if(q)update({assemblyResult:q.result,measurements:q.result.measurements,revision:q.revision})
 }
 return {update,setTab,dispose(){destroyed=true;unsubscribe?.();container.replaceChildren()},get tab(){return tab},get validation(){return validation},get metricCount(){return metricEffective(valuesFrom(latest))}}
}
