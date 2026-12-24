// Human Studio R1/B5: functional inspector for authoritative measurements and
// deliberately unbound future modules. No third-party UI/runtime dependency.
const groups={
 '整体与比例':[
 ['height','身高'],['head_ratio','头身比'],['armspan','臂展'],['body_width','身体宽度'],['body_depth','身体厚度'],
 ['torso_length','躯干长度'],['leg_length','腿长'],['arm_length','臂长'],
 ['shoulder_waist_ratio','肩腰宽度比'],['waist_hip_ratio','腰臀围比'],['leg_height_ratio','腿长／身高'],
 ['armspan_height_ratio','臂展／身高'],['torso_height_ratio','躯干／身高']],
 '肩颈与胸背':[
 ['neck_circ','颈围'],['neck_length','颈长'],['neck_width','颈宽'],['neck_depth','颈厚'],['neck_width_depth_ratio','颈宽厚比'],
 ['shoulder_width','肩宽'],['shoulder_slope','肩部倾角'],['shoulder_slope_left','肩部倾角 · 左'],['shoulder_slope_right','肩部倾角 · 右'],
 ['chest_circ','胸围'],['underbust_circ','下胸围'],['rib_width','胸廓宽'],['rib_depth','胸廓厚'],['rib_width_depth_ratio','胸廓宽厚比'],
 ['rib_length','胸廓长度'],['rib_length_left','胸廓长度 · 左'],['rib_length_right','胸廓长度 · 右']],
 '腰腹与骨盆':[['waist_circ','腰围'],['waist_width','腰宽'],['hip_circ','臀围'],['pelvis_width','骨盆宽'],['pelvis_depth','骨盆厚']],
 '手臂与双手':[],
 '腿部与双足':[]
}
function appendLR(group,key,label){groups[group].push([key,label],[key+'_left',label+' · 左'],[key+'_right',label+' · 右'])}
for(const [k,label] of [['arm_length','臂长'],['upper_arm_length','上臂长'],['forearm_length','前臂长'],['upper_arm_circ','上臂围'],['forearm_circ','前臂围'],['hand_length','手长'],['palm_length','手掌长'],['palm_width','手掌宽']])appendLR('手臂与双手',k,label)
groups['手臂与双手'].push(['upper_forearm_ratio','上臂／前臂长度比'])
for(const [k,label] of [['thigh_length','大腿长'],['calf_length','小腿长'],['thigh_circ','大腿围'],['calf_circ','小腿围'],['foot_length','足长'],['foot_width','足宽'],['forefoot_width','前脚掌宽']])appendLR('腿部与双足',k,label)
groups['腿部与双足'].push(['thigh_calf_ratio','大腿／小腿长度比'])
// arm_length is listed in whole body once and not counted twice.
groups['手臂与双手']=groups['手臂与双手'].filter(([k])=>k!=='arm_length')
export const METRICS=Object.freeze(Object.entries(groups).flatMap(([group,rows])=>rows.map(([id,label])=>Object.freeze({id,label,group,kind:id.includes('_ratio')?'ratio':id.startsWith('shoulder_slope')?'angle':'length'}))))
export function formatMetric(id,val){
 if(!Number.isFinite(val))return '未测得'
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
  add('missing','当前几何数据',false,'尚未完成真实组件计算');return {passed:false,checks,scope:'基础检查；不是生产验收'}
 }
 const b=assembly.components.body.geometry,h=assembly.components.head.localGeometry
 add('body-topology','身体拓扑与坐标',topologyValid(b,BODY_SIGNATURE,43642,54627,86988),'冻结身体：43,642 顶点 · 54,627 面 · 86,988 三角形；检查签名、计数、索引、有限值')
 add('head-topology','V2 独立头部',topologyValid(h,HEAD_SIGNATURE,19740,19710,38882),'19,740 顶点 · 19,710 面 · 38,882 三角形；此版本仍为候选头模')
 if(baseline?.body&&baseline?.head){
  const same=(g,r)=>eq(g.triangles,r.triangles)&&eq(g.faceCounts,r.faceCounts)&&eq(g.cornerIndices,r.cornerIndices)&&eq(g.uv,r.uv)
  add('frozen-buffers','连接关系及 UV 对照',same(b,baseline.body)&&same(h,baseline.head),'逐项比较中性冻结参考，未修改拓扑／UV')
  add('head-local','V2 局部几何保持',eq(h.positions,baseline.head.positions),'逐项校验 V2 局部坐标不因身体参数改变')
 }else{
  add('baseline-unavailable','连接关系及 UV 对照',false,'没有可信的中性基准，不能宣称逐项对照通过')
 }
 const world=assembly.components.head.worldPositions,z=assembly.headOffsetLegacyM
 let max=Infinity
 if(fin(world)&&world.length===h.positions.length&&Number.isFinite(z)){
  max=0;for(let i=0;i<world.length;i++)max=Math.max(max,Math.abs(world[i]-h.positions[i]-(i%3===2?z:0)))
 }
 add('head-translation','V2 头部刚性随动',max<=1e-8,Number.isFinite(max)?'最大位置偏差 '+(max*1000).toFixed(6)+' mm':'缺失有效刚性变换')
 const rim=assembly.neck?.bodyRimDiagnostics
 const rd=rim?.maxDeviationM,ha=rim?.hAgreementErrorM
 add('legacy-rim','旧身体颈环同步',Number.isFinite(rd)&&Number.isFinite(ha)&&rd<=1e-8&&ha<=1e-8,Number.isFinite(rd)&&Number.isFinite(ha)?'294 点颈环：刚性偏差 '+(rd*1000).toFixed(6)+' mm；位移一致性 '+(ha*1000).toFixed(6)+' mm':'缺失实际颈环诊断')
 const nails=assembly.components.nails?.components
 add('nails','指甲与趾甲组件',Array.isArray(nails)&&nails.length===20&&nails.every(x=>fin(x.geometry?.positions)),'20 个独立甲片：仅检查当前组件和有限坐标')
 const m=assembly.measurements
 add('metrics','测量结果',!!m&&METRICS.every(x=>Object.hasOwn(m,x.id)&&Number.isFinite(m[x.id])),'81 项实际 SI 测量全部具备有限数值；未测得的数据不填造数')
 const gap=assembly.neck?.gaps?.after?.bodyToHeadMapped?.maxMm
 return {passed:checks.every(x=>x.ok),checks,scope:'基础运行时检查：不涵盖完整自相交、关节变形、碰撞、人体美术验收或商业发布',neckGapMM:gap??null,joined:false,productionReady:false}
}
const TAB_DETAILS={
 Face:{title:'面部与眼睑',zh:'面部',items:[
  ['face.sculpt','面部雕刻','R0 在自主头模三处定位测试使用合成局部形态基，尚未批准 V2 语义区域与身份形态。'],
  ['face.landmark.edit','面部标志点','R0 局部标志点求解通过限定范围；完整 V2 解剖标志点数据等待验收。'],
  ['eye.eyelid.follow','眼睑跟随','R0 仅验证临时眼球与曲面跟随，闭眼仍有间隙。真实 V2 眼球及眼睑接触待完成。']
 ],note:'V2 面部只显示独立静态候选几何；未将旧脸形态库、旧眼球或口腔组件强行绑定。'},
 Pose:{title:'骨骼与姿态',zh:'姿态',items:[
  ['skeleton.convert','骨骼转换','R0 临时研究 rig 57→52 骨骼，单次肘部弯曲。正式骨骼、蒙皮和动作重定向尚未开发。']
 ],note:'当前显示标准 T-Pose 静态身体；没有可用生产骨骼或姿态编辑能力。'},
 Hair:{title:'毛发',zh:'毛发',items:[
  ['hair.curves.edit','导引毛发编辑','R0 在真实自主头模运行 480 条 guides、20,000 跟随曲线；尚未完成正式头皮数据、接触和合法资产分发。']
 ],note:'该历史算法验证并非当前编辑器中的实时毛发功能。'},
 Clothing:{title:'服装与软组织',zh:'服装',items:[
  ['clothing.pattern.edit','二维裁片','R0 在真实身体上运行原始两片式裁片的几何拟合。'],
  ['clothing.seam.edit','衣片缝合','R0 缝边拓扑、锚点和焊接粒子得到验证，不是动态穿着。'],
  ['cloth.solve','布料物理','R0 原生 CPU 探测报告缺少 Warp 依赖；没有完整 NeDO/Warp 求解验证。'],
  ['physics.xpbd.solve','软组织 XPBD','本阶段仅保留现有美术权重场和接口。没有体积代理、动态接触或物理求解器。']
 ],note:'衣片预览、动态布料、肌肉与软组织模拟没有提前进入正式开发；不提供虚假功能按钮或医学结论。'}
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
 const title=el('h2','hs-insp-heading','测量与检查'),muted=el('p','hs-insp-sub','实际几何 · Native SI')
 header.append(title,muted)
 const body=el('div','hs-insp-body')
 const root=el('div','hs-inspector');root.append(header,body);container.replaceChildren(root)
 function metricBody(){
  const fragment=document.createDocumentFragment()
  const controls=el('div','hs-insp-controls')
  const search=el('input','hs-insp-search');search.type='search';search.placeholder='搜索尺寸或英文 ID';search.setAttribute('aria-label','搜索测量项');search.value=filter
  const select=el('select','hs-insp-select');select.setAttribute('aria-label','测量分类')
  for(const k of ['All',...Object.keys(groups)]){const o=el('option','',k==='All'?'所有测量分类':k);o.value=k;select.append(o)}select.value=group
  controls.append(search,select)
  const countNode=el('p','hs-insp-count'),results=el('div','hs-insp-results')
  const valueNodes=new Map();let visibleRows=[];
  function refresh(){
   const current=valuesFrom(latest);
   const countText=metricEffective(current)+' / 81 项实时测量 · 显示 '+visibleRows.length+' 项';
   if(countNode.textContent!==countText)countNode.textContent=countText;
   for(const row of visibleRows){const node=valueNodes.get(row.id),text=current?formatMetric(row.id,current[row.id]):'等待计算';if(node.textContent!==text)node.textContent=text;}
  }
  function populate(){
   results.replaceChildren();valueNodes.clear()
   const q=filter.trim().toLowerCase(),rows=METRICS.filter(x=>(group==='All'||x.group===group)&&(!q||x.label.toLowerCase().includes(q)||x.id.toLowerCase().includes(q)))
   visibleRows=rows;let last=null
   for(const row of rows){
    if(row.group!==last){results.append(el('h4','hs-insp-group',row.group));last=row.group}
    const line=el('div','hs-insp-row');line.dataset.metricId=row.id
    const name=el('span','hs-insp-metric-label',row.label);name.title=row.id
    const value=el('output','hs-insp-value','等待计算');value.setAttribute('aria-label',row.label+' 测量值');valueNodes.set(row.id,value)
    line.append(name,value);results.append(line)
   }
   if(!rows.length)results.append(el('p','hs-insp-sub','没有匹配项'))
   refresh()
  }
  search.addEventListener('input',()=>{filter=search.value;populate()})
  select.addEventListener('change',()=>{group=select.value;populate()})
  populate()
  fragment.append(controls,countNode,results)
  // Only update values, never re-create focused search/group inputs on each slider update.
  return {fragment,populate,refresh}
 }
 function warningText(){const gap=getAssembly(latest)?.neck?.gaps?.after?.bodyToHeadMapped?.maxMm;return Number.isFinite(gap)?gap.toFixed(2)+' mm':'约 15.30 mm（B4 中性实测）'}
 function warnings(){
  const gapText=warningText()
  const box=el('div','hs-insp-warnings')
  box.append(sectionTitle('工程状态'),makeStatus('V2 颈部 · 未接合','当前最大映射距离：'+gapText+'。头部刚性随身体同步；无桥接、无自动焊接。'),makeStatus('V2 材质 · 尚未迁移','渲染使用灰模。皮肤材质参考保留；新头材质、法线／位移细节及头身连续性待验收。'))
  return box
 }
 function validationBox(){
  const box=el('div','hs-insp-validation')
  box.append(sectionTitle('运行时几何检查'))
  const button=el('button','hs-insp-check','检查当前几何');button.type='button';button.dataset.action='validate-geometry'
  const report=el('div','hs-insp-report');button.disabled=!getAssembly(latest)
  function draw(){
   report.replaceChildren()
   if(!validation){report.append(el('p','hs-insp-sub','验证实际拓扑、坐标有限性、V2 独立局部形态、旧身体颈环和测量。'));return}
   report.append(makeStatus(validation.passed?'基础检查通过 · 非最终验收':'基础检查未全部通过',validation.scope,validation.passed?'ok':'warning'))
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
     validation.checks.push({id:'quick-body',label:'身体快速静态质量检测',ok:quick.pass===true,detail:quick.scope??'仅静态几何'})
     if(Number.isFinite(quick.edgeLengthRatioP01))validation.checks.push({id:'quick-strain',label:'边长应变与翻转',ok:quick.possibleReversedTriangles===0&&quick.newDegenerateTriangles===0&&quick.edgeLengthRatioP01>=.62&&quick.edgeLengthRatioP99<=1.45,detail:'P01 / P99 '+quick.edgeLengthRatioP01.toFixed(3)+' / '+quick.edgeLengthRatioP99.toFixed(3)+'；新退化 '+quick.newDegenerateTriangles+'；可能翻转 '+quick.possibleReversedTriangles})
    }catch(e){
     validation.passed=false;validation.checks.push({id:'quick-body',label:'身体快速静态质量检测',ok:false,detail:String(e?.message??e)})
    }
   }
   draw()
  })
  draw();box.append(button,report);return {box,draw,button}
 }
 let live=null,warningNode=null,validator=null,lastWarningText=null
 function render(){
  title.textContent=tab==='Body'?'测量与检查':TAB_DETAILS[tab].title
  muted.textContent=tab==='Body'?'实际几何 · Native SI':'接口预留 · 暂无实现'
  body.replaceChildren();live=null;warningNode=null;validator=null;lastWarningText=warningText()
  if(tab==='Body'){
   live=metricBody();warningNode=warnings();validator=validationBox()
   // Important unresolved integration status is not hidden behind 81 metric rows.
   body.append(warningNode,validator.box,live.fragment)
  }else{
   const spec=TAB_DETAILS[tab];body.append(makeStatus('接口预留 / INTERFACE_ONLY',spec.note))
   for(const [id,label,note] of spec.items){
    const item=el('article','hs-insp-module');item.dataset.capability=id
    item.append(el('h3','',label),el('span','hs-insp-badge','未实现'),el('p','',note),el('small','',id))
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
