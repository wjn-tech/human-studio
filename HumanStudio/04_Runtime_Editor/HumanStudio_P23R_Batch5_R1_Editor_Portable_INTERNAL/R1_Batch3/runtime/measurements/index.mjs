// Port of Human Studio measurements engine.py + batch{1,3,4}.py.
// Coordinates in canonical world-space metres Z-up, front -Y. Values are SI
// (angles rad, ratios dimensionless); missing measurable closed sections are NaN.
import refs from './data.mjs'
const pt=(v,i)=>[v[3*i],v[3*i+1],v[3*i+2]]
const mean=(v,ids,axis)=>{let s=0;for(const i of ids)s+=v[3*i+axis];return s/ids.length}
const center=(v,ids)=>[0,1,2].map(a=>mean(v,ids,a))
const len=(a,b)=>Math.hypot(...a.map((x,i)=>x-b[i]))
const extremum=(v,ids,a,sign)=>{let i=ids[0];for(const j of ids)if(sign*v[3*j+a]>sign*v[3*i+a])i=j;return pt(v,i)}
const range=(r,a)=>{let lo=Infinity,hi=-Infinity;for(const p of r){lo=Math.min(lo,p[a]);hi=Math.max(hi,p[a])}return hi-lo}
const arg=(r,a,sign)=>r.reduce((x,p)=>sign*p[a]>sign*x[a]?p:x)
export function measurementContext(triangles,stage='b5'){return {...refs,triangles,stage}}
// Each cut node is identified by undirected canonical edge, not welded by position.
export function loops(v,tri,axis,plane){
 let q=plane
 for(const shift of [0,1e-10,-2e-10]){
   q=plane+shift;let equal=false
   for(let i=axis;i<v.length;i+=3)if(Math.abs(v[i]-q)<=1e-13){equal=true;break}
   if(!equal)break
 }
 const n=v.length/3, nodes=new Map(),sorted=[]
 function edge(a,b){
  if(a>b)[a,b]=[b,a]
  const key=a*n+b;let u=nodes.get(key)
  if(u===undefined){
   const A=pt(v,a),B=pt(v,b),t=(q-A[axis])/(B[axis]-A[axis])
   u={key,p:A.map((x,i)=>x+(B[i]-x)*t),links:new Set()};nodes.set(key,u);sorted.push(u)
  }
  return u
 }
 for(let t=0;t<tri.length;t+=3){
  const a=tri[t],b=tri[t+1],c=tri[t+2],sa=v[3*a+axis]>q,sb=v[3*b+axis]>q,sc=v[3*c+axis]>q
  if(sa===sb&&sb===sc)continue
  let u=[]
  if(sa!==sb)u.push(edge(a,b))
  if(sb!==sc)u.push(edge(b,c))
  if(sc!==sa)u.push(edge(c,a))
  if(u[0]!==u[1]){u[0].links.add(u[1]);u[1].links.add(u[0])}
 }
 sorted.sort((a,b)=>a.key-b.key)
 const seen=new Set(),out=[],axes=[0,1,2].filter(a=>a!==axis)
 for(const start of sorted){
  if(seen.has(start))continue
  const walk=[start];seen.add(start)
  for(const j of walk) for(const k of j.links)if(!seen.has(k)){seen.add(k);walk.push(k)}
  if(walk.length<3||walk.some(j=>j.links.size!==2))continue
  const ring=[start.p];let a=null,b=start
  for(let i=0;i<=walk.length;i++){
   const [x,y]=[...b.links].sort((i,j)=>i.key-j.key),k=x!==a?x:y
   if(k===start)break
   ring.push(k.p);a=b;b=k
  }
  if(ring.length!==walk.length)continue
  ring.push(ring[0])
  let area=0,length=0
  for(let i=1;i<ring.length;i++){const a=ring[i-1],b=ring[i];area+=a[axes[0]]*b[axes[1]]-b[axes[0]]*a[axes[1]];length+=len(a,b)}
  area=Math.abs(area)*.5
  if(area>1e-8)out.push({trace:ring,length,area})
 }
 return out
}
export function section(v,tri,axis,plane,component='torso'){
 if(![0,1,2].includes(axis)||!Number.isFinite(plane))throw new Error('invalid section plane')
 let candidates=loops(v,tri,axis,plane)
 if(axis!==0&&['negative','positive'].includes(component)){
  const sign=component==='negative'?-1:1
  candidates=candidates.filter(a=>a.trace.slice(0,-1).reduce((s,p)=>s+p[0],0)*sign>0)
 }
 return candidates.reduce((a,b)=>!a||b.area>a.area?b:a,null)
}
function baseMeasure(v,h,ctx,paths){
 const {triangles:tri,landmarks:l}=ctx,{points:P,groups:G,planes:K}=l
 const m={},cache=new Map(),rec=(k,value,path)=>{m[k]=value;if(paths&&path)paths[k]=path}
 for(const [k,c] of Object.entries(K)){
  const q=mean(v,c.donors,c.axis)+c.offset_m,key=[c.axis,q,c.component].join('|')
  if(!cache.has(key))cache.set(key,section(v,tri,c.axis,q,c.component))
  const r=cache.get(key)
  if(!r){m[k]=NaN;continue}
  rec(k,k==='rib_width'||k==='pelvis_width'?range(r.trace,0):k==='rib_depth'?range(r.trace,1):r.length,r.trace)
 }
 for(const k of ['upper_arm_circ','forearm_circ','thigh_circ','calf_circ'])m[k]=(m[k+'_right']+m[k+'_left'])*.5
 const ground=extremum(v,G.floor,2,-1)[2],top=h,neck=mean(v,G.neck_upper,2),ht=top-ground
 rec('height',ht,[[0,0,ground],[0,0,top]])
 rec('head_ratio',ht/Math.max(top-neck,1e-8),[[0,0,neck],[0,0,top]])
 const xl=extremum(v,G.hand_left,0,1),xr=extremum(v,G.hand_right,0,-1)
 rec('armspan',xl[0]-xr[0],[xr,xl])
 const a=pt(v,P.shoulder_left),b=pt(v,P.shoulder_right)
 rec('shoulder_width',a[0]-b[0],[b,a])
 const crotch=pt(v,P.crotch),n=pt(v,P.anterior_neck_base)
 rec('torso_length',n[2]-crotch[2],[crotch,n])
 rec('leg_length',crotch[2]-ground,[crotch,[crotch[0],crotch[1],ground]])
 for(const s of ['left','right']){
  const [a,b,w]=['acromion','elbow','wrist'].map(k=>center(v,G[k+'_axis_'+s]))
  const hi=s==='left'?xl:xr
  rec('arm_length_'+s,len(a,b)+len(b,w),[a,b,w])
  rec('hand_length_'+s,len(w,hi),[w,hi])
  for(const [k,group,axis] of [['foot_length','foot',1],['foot_width','forefoot',0]]){
   const p=extremum(v,G[group+'_'+s],axis,-1),q=extremum(v,G[group+'_'+s],axis,1)
   rec(k+'_'+s,q[axis]-p[axis],[p,q])
  }
 }
 for(const k of ['arm_length','hand_length','foot_length','foot_width'])m[k]=.5*(m[k+'_left']+m[k+'_right'])
 return m
}
function augment1(m,v,ctx,paths){
 const {triangles:tri,landmarks:l,b1:r}=ctx,{points:P,groups:G}=l
 const rec=(k,value,path)=>{m[k]=value;if(paths&&path)paths[k]=path}
 const xc=mean(v,G.neck_upper,0)
 for(const [name,axes] of Object.entries({body:['width','depth'],neck:['width','depth'],pelvis:['depth'],waist:['width']})){
  const c=r.planes[name],level=mean(v,c.donors,2)+c.offset_m
  const candidates=loops(v,tri,2,level).filter(x=>{
   const p=x.trace.slice(0,-1)
   return p.some(q=>q[0]<xc)&&p.some(q=>q[0]>xc)
  })
  const rr=candidates.reduce((a,b)=>!a||b.area>a.area?b:a,null)
  for(const type of axes){
   const ax=type==='width'?0:1
   if(!rr){rec(name+'_'+type,NaN);continue}
   const t=rr.trace,a=arg(t,ax,-1).slice(),b=arg(t,ax,1).slice()
   a[1-ax]=b[1-ax]=.5*(a[1-ax]+b[1-ax])
   rec(name+'_'+type,range(t,ax),[a,b])
  }
 }
 const crotch=pt(v,P.crotch),low=pt(v,P.anterior_neck_base),upper=center(v,G.neck_upper)
 const line=(a,b)=>[a,[a[0],a[1],b[2]]]
 rec('torso_length',low[2]-crotch[2],line(crotch,low))
 rec('neck_length',upper[2]-low[2],line(low,upper))
 for(const name of ['rib_length','shoulder_slope']){
  for(const s of ['left','right']){
   const a=pt(v,r.points[name==='rib_length'?'rib_low_'+s:'slope_inside_'+s])
   const b=pt(v,name==='rib_length'?r.points['rib_high_'+s]:P['shoulder_'+s])
   if(name==='rib_length')rec(name+'_'+s,b[2]-a[2],line(a,b))
   else rec(name+'_'+s,Math.atan2(a[2]-b[2],Math.abs(b[0]-a[0])),[a,[b[0],a[1],b[2]]])
  }
  rec(name,.5*(m[name+'_left']+m[name+'_right']))
 }
 for(const [n,a,b] of [
  ['shoulder_waist_ratio','shoulder_width','waist_width'],['waist_hip_ratio','waist_circ','hip_circ'],['leg_height_ratio','leg_length','height'],['armspan_height_ratio','armspan','height'],['torso_height_ratio','torso_length','height'],['neck_width_depth_ratio','neck_width','neck_depth'],['rib_width_depth_ratio','rib_width','rib_depth']
 ])rec(n,m[b]>0?m[a]/m[b]:NaN)
}
function augment3(m,v,ctx,paths){
 const r=ctx.b3
 const emit=(k,a,b)=>{m[k]=len(a,b);if(paths)paths[k]=[a,b]}
 for(const s of ['left','right']){
  const [a,b,c]=['acromion','elbow','wrist'].map(k=>center(v,r.arm[s][k]))
  emit('upper_arm_length_'+s,a,b);emit('forearm_length_'+s,b,c)
  const [hip,knee,ankle]=['upper_thigh','knee','ankle'].map(k=>{
   const q=r.leg[s][k],p=[0,0,0]
   for(let i=0;i<q.weights.length;i++)for(let j=0;j<3;j++)p[j]+=q.weights[i]*v[3*q.vertex_indices[i]+j]
   return p
  })
  emit('thigh_length_'+s,hip,knee);emit('calf_length_'+s,knee,ankle)
 }
 for(const k of ['upper_arm_length','forearm_length','thigh_length','calf_length'])m[k]=.5*(m[k+'_left']+m[k+'_right'])
 m.upper_forearm_ratio=m.upper_arm_length/Math.max(m.forearm_length,1e-15)
 m.thigh_calf_ratio=m.thigh_length/Math.max(m.calf_length,1e-15)
}
function augment4(m,v,ctx,paths){
 const loop=([e,a])=>e.map(([i,j],k)=>pt(v,i).map((x,b)=>x*(1-a[k])+a[k]*v[3*j+b]))
 const width=(p,a)=>{const x=arg(p,a,-1),y=arg(p,a,1),z=x.slice();z[a]=y[a];return [y[a]-x[a],[x,z]]}
 const meanPoints=(p,a)=>p.reduce((s,x)=>s+x[a],0)/p.length
 for(const [s,r] of Object.entries(ctx.b4)){
  const pm=loop(r.palm),f=loop(r.foot),w=center(v,r.wrist),target=meanPoints(pm,0),x=w.slice();x[0]=target
  const f0=extremum(v,r.foot_mask,1,-1),f1=f0.slice();f1[1]=extremum(v,r.foot_mask,1,1)[1]
  for(const [name,[val,p]] of Object.entries({palm_length:[Math.abs(target-w[0]),[w,x]],palm_width:width(pm,1),forefoot_width:width(f,0),foot_length:[f1[1]-f0[1],[f0,f1]]})){
   const k=name+'_'+s
   if(!(k in m)){m[k]=val;if(paths)paths[k]=p}
  }
 }
 for(const k of ['palm_length','palm_width','forefoot_width','foot_length'])if(!(k in m))m[k]=.5*(m[k+'_left']+m[k+'_right'])
}
function evaluate(v,h,c,paths,stageOverride){
 const ctx=c?.landmarks?c:measurementContext(c?.triangles,c?.stage)
 if(!ctx.triangles||ctx.triangles.length%3||v.length!==ctx.vertexCount*3||ctx.triangles.length!==ctx.triangleCount*3||!v.every(Number.isFinite)||!Number.isFinite(h))throw new Error('invalid canonical measurement geometry/head top')
 const stage=stageOverride??ctx.stage??'b5'
 if(!['p22','b1','b2','b3','b4','b5'].includes(stage))throw new Error('invalid measurement stage')
 const m=baseMeasure(v,ctx.headTop+h,ctx,paths)
 if(stage!=='p22')augment1(m,v,ctx,paths)
 if(['b3','b4','b5'].includes(stage))augment3(m,v,ctx,paths)
 if(['b4','b5'].includes(stage))augment4(m,v,ctx,paths)
 return m
}
// h is current displacement of the legacy P1.8 head top, not absolute Z.
export function measure(v,h,ctx,stage){return evaluate(v,h,ctx,null,stage)}
export function measureWithPaths(v,h,ctx,stage){const paths={};return {values:evaluate(v,h,ctx,paths,stage),paths}}
export {refs as measurementReferences}
