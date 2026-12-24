/** R1 Batch4 engineering-only V2 neck prototype.
 * Not an art fit, not a weld. Neither topology nor head local positions mutate.
 * Canonical body and head mesh polygon arrays must match independently hashed R1 identities.
 */
const TAU=2*Math.PI, EXPECTED_COORD={up:'Z',forward:'-Y',handedness:'right'};
const EXPECTED_BODY='4ed7f336dfc2ead62942bc4b8409ace649f1ccfd2c03d9d71219080ce53c685a';
const EXPECTED_HEAD='a72874d42279a14406eeb39f4dc893227436410054674788300fd745b436edc8';
const EXPECTED_BODY_REST='93b72862dc98eed234e5a919ea09c6aee0fe403e39e024a88152362638a29438';
const EXPECTED_HEAD_REST='cdd942c051a5cc33e0a625fbe4c091a7acba7d37a0f6658f7044ce8e6dabfa20';
const RIGID_TOL=2e-8;
const point=(a,i)=>[a[i*3],a[i*3+1],a[i*3+2]];
const sub=(a,b)=>a.map((x,i)=>x-b[i]), add=(a,b)=>a.map((x,i)=>x+b[i]);
const norm=a=>Math.hypot(...a);
const cross2=(a,b)=>a[0]*b[1]-a[1]*b[0];
const angle=v=>{const a=Math.atan2(v[1],v[0]);return a<0?a+TAU:a;};
const blend=(a,b,t)=>a.map((x,i)=>x+(b[i]-x)*t);
const clone=x=>structuredClone(x);

function u32le(array){
 const b=new Uint8Array(array.length*4),v=new DataView(b.buffer);
 for(let k=0;k<array.length;k++){
  if(!Number.isSafeInteger(array[k])||array[k]<0||array[k]>0xffffffff)throw Error('Invalid canonical uint32');
  v.setUint32(4*k,array[k],true);
 }
 return b;
}
async function topologyHash(counts,indices){
 const a=u32le(counts),b=u32le(indices),c=new Uint8Array(a.length+b.length);c.set(a);c.set(b,a.length);
 return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',c)),x=>x.toString(16).padStart(2,'0')).join('');
}
async function restPositionHash(positions){
 const buf=new Uint8Array(positions.length*4),view=new DataView(buf.buffer);
 for(let i=0;i<positions.length;i++){if(positions[i]!==Math.fround(positions[i]))throw Error('Canonical source coordinates not exact Float32 values');view.setFloat32(i*4,positions[i],true);}
 return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',buf)),x=>x.toString(16).padStart(2,'0')).join('');
}
function makeMesh(m,label){
 if(!m)throw Error(label+' mesh required');
 const positions=new Float64Array(m.positions??m.v??[]);
 const rawCounts=m.faceCounts??[],rawIndices=m.cornerIndices??[];
 // Validate input before conversion, to prevent integer truncation hiding mismatch.
 u32le(rawCounts);u32le(rawIndices);
 const faceCounts=new Uint32Array(rawCounts),cornerIndices=new Uint32Array(rawIndices);
 const topology=m.topology??m.meta?.topology;
 if(!topology||positions.length!==3*topology.vertexCount||faceCounts.length!==topology.faceCount||cornerIndices.length!==topology.cornerCount)throw Error(label+' mesh topology counts mismatch');
 if(!positions.every(Number.isFinite)||faceCounts.some(n=>n<3)||faceCounts.reduce((a,b)=>a+b,0)!==cornerIndices.length||cornerIndices.some(n=>n>=topology.vertexCount))throw Error(label+' malformed coordinates/polygon indices');
 const coord=m.coordinateSystem??m.meta?.coordinateSystem;
 if(coord&&Object.keys(EXPECTED_COORD).some(k=>coord[k]!==EXPECTED_COORD[k]))throw Error(label+' coordinate system mismatch');
 if((m.unit??m.meta?.unit)&& (m.unit??m.meta?.unit)!=='m')throw Error(label+' non-metre units');
 // Current bundle is explicitly baked to canonical metre Z-up.
 return {positions,faceCounts,cornerIndices,topology:clone(topology),coordinateSystem:clone(EXPECTED_COORD),unit:'m'};
}
function boundaryLoops(mesh){
 const e=new Map(),{faceCounts,cornerIndices}=mesh;let j=0;
 for(const n of faceCounts){
  const set=new Set();
  for(let k=0;k<n;k++){
   const a=cornerIndices[j+k],b=cornerIndices[j+(k+1)%n];
   if(a===b||set.has(a))throw Error('Degenerate polygon in topology');
   set.add(a); const key=a<b?a+','+b:b+','+a;
   const entry=e.get(key)??{a,b,n:0};entry.n++;
   if(entry.n>2)throw Error('Nonmanifold canonical edge');
   e.set(key,entry);
  }
  j+=n;
 }
 const adj=new Map();
 function add(a,b){if(!adj.has(a))adj.set(a,[]);adj.get(a).push(b);}
 for(const {a,b,n} of e.values())if(n===1){add(a,b);add(b,a);}
 for(const [i,ns] of adj)if(ns.length!==2)throw Error('Nonclosed boundary at '+i);
 const seen=new Set(),loops=[];
 for(const start of adj.keys()){
  if(seen.has(start))continue;
  const loop=[start];seen.add(start);let prev=start,c=adj.get(start)[0];
  while(c!==start){
   if(seen.has(c))throw Error('Overlapping boundary loops');
   loop.push(c);seen.add(c);const [x,y]=adj.get(c);const n=x===prev?y:x;prev=c;c=n;
  }
  loops.push(loop);
 }
 return loops;
}
function selectLoop(mesh,ids,expectedCount,label){
 if(!Array.isArray(ids)||ids.length!==expectedCount||new Set(ids).size!==expectedCount||ids.some(i=>!Number.isSafeInteger(i)||i<0||i>=mesh.topology.vertexCount))throw Error(label+' invalid raw neck ids');
 const all=boundaryLoops(mesh),idset=new Set(ids),loop=all.find(l=>l.length===ids.length&&l.every(i=>idset.has(i)));
 if(!loop)throw Error(label+' raw ids do not exactly identify a topology boundary loop');
 const canonicalZ=point(mesh.positions,loop[0])[2];
 if(Math.max(...loop.map(i=>Math.abs(point(mesh.positions,i)[2]-canonicalZ)))>1e-5||Math.abs(canonicalZ-1.488)>1e-5)throw Error(label+' unexpected non-neck boundary location');
 return {loop,allCounts:all.map(x=>x.length).sort((a,b)=>b-a)};
}
function bounds(p,ids){
 let lo=[Infinity,Infinity,Infinity],hi=[-Infinity,-Infinity,-Infinity];
 for(const i of ids){const v=point(p,i);for(let k=0;k<3;k++){lo[k]=Math.min(lo[k],v[k]);hi[k]=Math.max(hi[k],v[k]);}}
 return {min:lo,max:hi,center:blend(lo,hi,.5)};
}
function angularLoop(mesh,loop,origin,label){
 // Topology loop comes from actual edge adjacency. Rotate and normalize CCW,
 // then explicitly check each successive angle (including wrap).
 const p=mesh.positions, xy=i=>sub(point(p,i),origin);
 const rawAngles=loop.map(i=>angle(xy(i)));
 let signed=0;
 for(let i=0;i<loop.length;i++){
   let d=rawAngles[(i+1)%loop.length]-rawAngles[i];
   if(d>Math.PI)d-=TAU;else if(d< -Math.PI)d+=TAU;signed+=d;
 }
 if(Math.abs(Math.abs(signed)-TAU)>1e-7)throw Error(label+' angular winding/center invalid');
 const ordered=signed>0?loop.slice():loop.slice().reverse();
 const a=ordered.map(i=>angle(xy(i)));
 let start=a.indexOf(Math.min(...a));
 const ids=ordered.slice(start).concat(ordered.slice(0,start));
 const angles=ids.map(i=>angle(xy(i)));
 for(let j=1;j<angles.length;j++)if(angles[j]<=angles[j-1]+1e-11)throw Error(label+' angular order not strictly monotonic');
 return {ids,angles,minAngularStep:Math.min(...angles.map((x,i)=>(i===angles.length-1?angles[0]+TAU:angles[i+1])-x))};
}
function mapLoop(fromMesh,fromLoop,toMesh,toLoop,center){
 const result=[],L=toLoop.ids.length;
 for(let k=0;k<fromLoop.ids.length;k++){
  const theta=fromLoop.angles[k],id=fromLoop.ids[k],ray=[Math.cos(theta),Math.sin(theta)];
  let i=toLoop.angles.findIndex(a=>a>theta)-1;
  if(i===-2||i===-1)i=L-1;
  const j=(i+1)%L,A=toLoop.ids[i],B=toLoop.ids[j];
  const a=sub(point(toMesh.positions,A),center),d=sub(point(toMesh.positions,B),point(toMesh.positions,A));
  const den=cross2(ray,d);
  if(Math.abs(den)<1e-14)throw Error('Degenerate angular segment');
  let t=-cross2(ray,a)/den;
  if(t < -1e-8 || t > 1+1e-8)throw Error('Ray-segment parameter outside boundary edge');
  t=Math.max(0,Math.min(1,t));
  const hit=blend(point(toMesh.positions,A),point(toMesh.positions,B),t),relative=sub(hit,center);
  if(ray[0]*relative[0]+ray[1]*relative[1]<0||Math.abs(cross2(ray,relative))>1e-8)throw Error('Ray-segment hit not on shared positive axis');
  result.push({sourceId:id,targetEdge:[A,B],t,thetaRadians:theta});
 }
 return result;
}
function quantile(arr,f){let i=(arr.length-1)*f,j=Math.floor(i);return arr[j]+(arr[Math.min(j+1,arr.length-1)]-arr[j])*(i-j);}
function statsM(values){
 const s=values.slice().sort((a,b)=>a-b);
 return {minMm:s[0]*1000,medianMm:quantile(s,.5)*1000,p95Mm:quantile(s,.95)*1000,maxMm:s[s.length-1]*1000,rmsMm:Math.sqrt(s.reduce((n,x)=>n+x*x,0)/s.length)*1000};
}
const mapPoint=(p,r)=>blend(point(p,r.targetEdge[0]),point(p,r.targetEdge[1]),r.t);
function distances(source,target,map){return map.map(row=>norm(sub(point(source,row.sourceId),mapPoint(target,row))));}
function pointSegmentDistance(p,a,b){
 const e=sub(b,a),q=sub(p,a),d=e.reduce((t,x,i)=>t+x*x,0),z=q.reduce((t,x,i)=>t+x*e[i],0);
 return norm(sub(p,blend(a,b,d?Math.max(0,Math.min(1,z/d)):0)));
}
function nearestDistances(source,ids,target,targetIds){
 const q=targetIds.map(i=>point(target,i));
 return ids.map(i=>{const p=point(source,i);let d=Infinity;
  for(let k=0;k<q.length;k++)d=Math.min(d,pointSegmentDistance(p,q[k],q[(k+1)%q.length]));return d;});
}
function gapStats(b,h,b2h,h2b,bIds,hIds,nearest=false){
 const result={bodyToHeadMapped:statsM(distances(b,h,b2h)),headToBodyMapped:statsM(distances(h,b,h2b))};
 if(nearest){result.bodyToHeadNearestBoundarySegment=statsM(nearestDistances(b,bIds,h,hIds));result.headToBodyNearestBoundarySegment=statsM(nearestDistances(h,hIds,b,bIds));}
 return result;
}
function normalGap(a,b,rows){
 if(!a||!b)throw Error('Both vertex normal arrays required');
 const angles=rows.map(r=>{
  const x=point(a,r.sourceId),y=mapPoint(b,r);
  const nx=norm(x),ny=norm(y);if(!nx||!ny||!Number.isFinite(nx+ny))throw Error('Invalid normal direction');
  const d=x.reduce((s,v,i)=>s+v*y[i],0)/(nx*ny);
  return Math.acos(Math.max(-1,Math.min(1,d)))*180/Math.PI;
 }).sort((x,y)=>x-y);
 return {medianDeg:quantile(angles,.5),p95Deg:quantile(angles,.95),maxDeg:angles.at(-1)};
}
export async function createNeckInterface({body,head,descriptor}) {
 if(!descriptor||descriptor.bodyTopologySignature!==EXPECTED_BODY||descriptor.headTopologySignature!==EXPECTED_HEAD)throw Error('Unexpected V2 boundary descriptor identity');
 const B=makeMesh(body,'body'),H=makeMesh(head,'head'),bh=await topologyHash(B.faceCounts,B.cornerIndices),hh=await topologyHash(H.faceCounts,H.cornerIndices);
 if(B.topology.signature!==bh||H.topology.signature!==hh||bh!==EXPECTED_BODY||hh!==EXPECTED_HEAD)throw Error('Neck topology signature mismatch');
 const br=await restPositionHash(B.positions),hr=await restPositionHash(H.positions);
 if(br!==EXPECTED_BODY_REST||hr!==EXPECTED_HEAD_REST)throw Error('Neck neutral source geometry checksum mismatch');
 const bb=selectLoop(B,descriptor.bodyBoundaryIndices,294,'body'),hb=selectLoop(H,descriptor.headBoundaryIndices,170,'head');
 const bboxB=bounds(B.positions,bb.loop),bboxH=bounds(H.positions,hb.loop);
 const center=blend(bboxB.center,bboxH.center,.5);
 const bo=angularLoop(B,bb.loop,center,'body'),ho=angularLoop(H,hb.loop,center,'head');
 const b2h=mapLoop(B,bo,H,ho,center),h2b=mapLoop(H,ho,B,bo,center);
 const neutralGap=gapStats(B.positions,H.positions,b2h,h2b,bo.ids,ho.ids,true);
 const neutralMapped=[distances(B.positions,H.positions,b2h),distances(H.positions,B.positions,h2b)];
 const transformBase={
   coordinateSystem:clone(EXPECTED_COORD),unit:'m',scale:1,rotationQuaternionXYZW:[0,0,0,1],
   descriptor:'Source head world coordinates already baked. Identity scale and rotation. Only rigid translation derived from body rim is permitted.',
   renderCoordinateRotation:{mapping:'(x,y,z)->(x,z,-y)',unit:'m',handedness:'right'}
 };
 const metadata={format:'humanstudio.neck-interface-prototype',version:'2.0.0-provisional.1',status:'engineering-only; independent non-welded components; not art-approved',bodyTopologySignature:bh,headTopologySignature:hh,bodyNeutralPositionSHA256:br,headNeutralPositionSHA256:hr,bodyBoundaryCount:bo.ids.length,headBoundaryCount:ho.ids.length,bodyAllBoundaryLoopCounts:bb.allCounts,headAllBoundaryLoopCounts:hb.allCounts,bodyBoundaryIds:bo.ids,headBoundaryIds:ho.ids,
   commonCenterM:center,bounds:{body:bboxB,head:bboxH},method:'same common polar angle to actual opposing segment; monotonic topology loop, no nearest-vertex snapping, no geometry mutation',minAngularStepRadians:{body:bo.minAngularStep,head:ho.minAngularStep},bodyToHead:b2h,headToBody:h2b,transformBase,neutralGap,bridge:{enabled:false,generated:false,reason:'No zipper/weld/connector geometry in R1 Batch4; source gaps intentionally visible.'},
   hooks:{normalContinuity:'mapped vertex-normal angular diagnostic only; no split-normal continuity surgery; not verified seamless',materialContinuity:'semantic skin/material bridge requires future shader/texture review; no alteration performed'}
 };
 function sync(bodyResult,{nearest=true}={}){
  if(bodyResult.topologySignature!==undefined&&bodyResult.topologySignature!==bh)throw Error('Body deformation topology identity mismatch');
  const v=bodyResult.v??bodyResult.positions,h=bodyResult.h;
  if(!v||v.length!==B.positions.length||Array.prototype.some.call(v,x=>!Number.isFinite(x))||!Number.isFinite(h))throw Error('Malformed body deformation');
  let mean=[0,0,0];const delta=bo.ids.map(i=>sub(point(v,i),point(B.positions,i)));
  for(const d of delta)for(let j=0;j<3;j++)mean[j]+=d[j]/delta.length;
  const maxResidual=Math.max(...delta.map(d=>norm(sub(d,mean))));
  const scalarAgreement=norm(sub(mean,[0,0,h]));
  if(maxResidual>RIGID_TOL||scalarAgreement>RIGID_TOL)throw Error('Nonrigid body rim delta or scalar h disagrees; requires new authored neck interface');
  // Exact mean-derived rigid displacement; only expected Z shift permitted,
  // runtime h is the existing exact rigid translation contract.
  const translationM=[0,0,h],world=new Float64Array(H.positions);
  if(h!==0)for(let i=2;i<world.length;i+=3)world[i]+=h;
  const before=gapStats(v,H.positions,b2h,h2b,bo.ids,ho.ids,nearest),after=gapStats(v,world,b2h,h2b,bo.ids,ho.ids,nearest);
  const newMapped=[distances(v,world,b2h),distances(world,v,h2b)];
  const drift=Math.max(...newMapped.flatMap((a,j)=>a.map((x,i)=>Math.abs(x-neutralMapped[j][i]))));
  return {headLocalPositions:H.positions.slice(),headWorldPositions:world,transform:{...clone(transformBase),translationM,translationRenderM:[0,h,0]},
    bodyRimDiagnostics:{meanDeltaM:mean,maxDeviationM:maxResidual,hAgreementErrorM:scalarAgreement,rigidToleranceM:RIGID_TOL},
    gaps:{definition:'mapped common-polar ray gaps and optionally true nearest boundary-segment distances; gap remains, not watertight',before,after,neutral:clone(neutralGap),maxMappedGapDriftFromNeutralMm:drift*1000},
    bridge:clone(metadata.bridge),hooks:clone(metadata.hooks)
  };
 }
 function normalContinuity(bodyVertexNormals,headVertexNormals){
  if(bodyVertexNormals.length!==B.positions.length||headVertexNormals.length!==H.positions.length)throw Error('Normal domain topology mismatch');
  return {status:'diagnostic only; no claim of seam normal continuity, no changes',bodyToHead:normalGap(bodyVertexNormals,headVertexNormals,b2h),headToBody:normalGap(headVertexNormals,bodyVertexNormals,h2b)};
 }
 return Object.freeze({describe:()=>clone(metadata),sync,normalContinuity,materialContinuity:()=>({status:'interface only; skin/material continuity unverified',bodyMaterialBinding:null,headMaterialBinding:null,requires:'future material-compatible review and topology-matched neck shader/UV validation'})});
}
