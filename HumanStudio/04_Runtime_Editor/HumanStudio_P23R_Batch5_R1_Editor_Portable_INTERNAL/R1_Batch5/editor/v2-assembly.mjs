/** P2.3R B5 assembly. Verified additive final V2 pack; original R1 body bundle unchanged. */
import {loadBundle,loadBrowserBundle} from '../../R1_Batch4/assembly/r1-loader/asset-loader.mjs';
const BODY_SIG='4ed7f336dfc2ead62942bc4b8409ace649f1ccfd2c03d9d71219080ce53c685a';
const HEAD_SIG='a72874d42279a14406eeb39f4dc893227436410054674788300fd745b436edc8';
const yes=(ok,m)=>{if(!ok)throw Error(m);};
const eq=(a,b)=>a?.length===b?.length&&a.every((x,i)=>x===b[i]);
const finite=x=>x?.every(Number.isFinite);
const clone=structuredClone;
const norm=(x,y,z)=>{const l=Math.hypot(x,y,z)||1;return [x/l,y/l,z/l];};
export const loadV2Bundle=options=>loadBundle(options);
export const loadBrowserV2Bundle=base=>loadBrowserBundle(base,{mode:'internal'});
function transformPositions(p,m){
 const out=new Float64Array(p.length);
 for(let i=0;i<p.length;i+=3){const x=p[i],y=p[i+1],z=p[i+2];
  out[i]=m[0]*x+m[1]*y+m[2]*z+m[3];out[i+1]=m[4]*x+m[5]*y+m[6]*z+m[7];out[i+2]=m[8]*x+m[9]*y+m[10]*z+m[11];}
 return out;
}
function transformNormals(n,m){
 if(!n)return undefined;
 if(m[0]===1&&m[1]===0&&m[2]===0&&m[4]===0&&m[5]===1&&m[6]===0&&m[8]===0&&m[9]===0&&m[10]===1)return n.slice();
 const a=m[0],b=m[1],c=m[2],d=m[4],e=m[5],f=m[6],g=m[8],h=m[9],i=m[10];
 const co=[e*i-f*h,f*g-d*i,d*h-e*g,c*h-b*i,a*i-c*g,b*g-a*h,b*f-c*e,c*d-a*f,a*e-b*d];
 const det=a*co[0]+b*co[1]+c*co[2];yes(Math.abs(det)>1e-10,'Invalid actor normal transform');
 const out=new Float32Array(n.length),sign=Math.sign(det);
 for(let j=0;j<n.length;j+=3){const x=n[j],y=n[j+1],z=n[j+2];out.set(norm(sign*(co[0]*x+co[1]*y+co[2]*z),sign*(co[3]*x+co[4]*y+co[5]*z),sign*(co[6]*x+co[7]*y+co[8]*z)),j);}
 return out;
}
function matrix(spec){
 const m=Array.isArray(spec.matrixWorld?.[0])?spec.matrixWorld.flat():spec.matrixWorld;
 yes(m?.length===16&&m.every(Number.isFinite)&&m[12]===0&&m[13]===0&&m[14]===0&&m[15]===1,'Missing or invalid V2 source matrix');
 return m.slice();
}
function geometry(mesh,positions=mesh.positions,normals=mesh.normals,cornerNormals=mesh.cornerNormals){
 return {...mesh,positions:positions.slice(),normals:normals?.slice(),cornerNormals:cornerNormals?.slice()};
}
function decodedMetadata(bundle){
 const rows=[];
 for(const r of bundle.assets.values())for(const [path,v]of r.metadata)rows.push({asset:r.asset.id,path,value:v});
 return rows;
}
function findMapping(bundle){
 const row=bundle.assets.get('v2.neck.mapping')?.metadata.get('integration/Neck_Integration_Spec.json');
 yes(row?.mapping?.body?.source&&row?.mapping?.head?.source&&row.pairedBodySignature===BODY_SIG&&row.headSignature===HEAD_SIG,'Actual V2 neck mapping/signature mismatch');return row;
}
export function prepareV2Actors(bundle){
 yes(bundle?.assets instanceof Map,'Byte-verified V2 additive bundle required');
 const actors=new Map();
 for(const [id,r]of bundle.assets){
  if(!r.mesh||!id.startsWith('v2.'))continue;
  yes(r.licenseInternalOnly,'V2 source rights must remain internal-only');
  const local=r.mesh,spec=local.meshSpec??{};
  const m=matrix(spec);
  const g=geometry(local,transformPositions(local.positions,m),transformNormals(local.normals,m),transformNormals(local.cornerNormals,m));
  actors.set(id,{id,objectName:spec.objectName??id,role:spec.role??id,localGeometry:local,geometry:g,matrixWorld:m,materialSlots:spec.materials??[],asset:r.asset});
 }
 const registry=bundle.assets.get('v2.assembly.metadata')?.metadata.get('integration/V2_Actor_Registry.json');
 yes(registry?.bodyTopologySignature===BODY_SIG&&registry.actors.length===21&&actors.size===20&&registry.actors.filter(r=>r.meshSpecPath).length===20&&registry.actors.filter(r=>r.meshSpecPath).every(r=>actors.has(r.id)&&actors.get(r.id).objectName===r.objectName)&&registry.actors.some(r=>r.id==='v2.jaw.reference'&&!r.meshSpecPath),'V2 source actor inventory mismatch');
 yes(actors.has('v2.head')&&actors.has('v2.neck'),'Missing final V2 head/connector');
 yes(actors.get('v2.head').geometry.signature===HEAD_SIG,'Wrong final V2 head topology');
 return actors;
}
function seamNormals(g,ids){
 const map=new Map(ids.map((x,i)=>[x,i])),a=new Float64Array(ids.length*3);
 for(let c=0;c<g.cornerIndices.length;c++){const i=map.get(g.cornerIndices[c]);if(i!==undefined){a[3*i]+=g.cornerNormals[3*c];a[3*i+1]+=g.cornerNormals[3*c+1];a[3*i+2]+=g.cornerNormals[3*c+2];}}
 for(let i=0;i<a.length;i+=3)a.set(norm(a[i],a[i+1],a[i+2]),i);
 return a;
}
function pairedMax(a,idsA,b,idsB){
 let max=0;for(let i=0;i<idsA.length;i++){const p=3*idsA[i],q=3*idsB[i];max=Math.max(max,Math.hypot(a[p]-b[q],a[p+1]-b[q+1],a[p+2]-b[q+2]));}return max;
}
function translated(v,h){const x=v.slice();if(h!==0)for(let i=2;i<x.length;i+=3)x[i]+=h;return x;}
function radians(x){return x<0?x+2*Math.PI:x;}
function makeNeckSync(actors,descriptor){
 const n=actors.get('v2.neck').geometry,head=actors.get('v2.head').geometry,cfg=descriptor.mapping;
 const bid=cfg.body.connector,hid=cfg.head.connector,bsource=cfg.body.source,hsource=cfg.head.source;
 yes(bid.length===294&&hid.length===170&&bsource.length===294&&hsource.length===170,'Invalid V2 collar mapping');
 const p=n.positions,N=p.length/3;
 const average=(ids,k)=>ids.reduce((s,i)=>s+p[3*i+k],0)/ids.length;
 const cx=(average(bid,0)+average(hid,0))*.5,cy=(average(bid,1)+average(hid,1))*.5,z0=average(bid,2),z1=average(hid,2);
 const angle=Array.from({length:N},(_,i)=>radians(Math.atan2(p[3*i+1]-cy,p[3*i]-cx)));
 const plan=ids=>{
  const sorted=ids.map((id,i)=>({i,theta:angle[id]})).sort((a,b)=>a.theta-b.theta);
  return angle.map(theta=>{
   let j=sorted.findIndex(x=>x.theta>theta)-1;if(j<0)j=sorted.length-1;
   const a=sorted[j],b=sorted[(j+1)%sorted.length],end=b.theta+(j===sorted.length-1?2*Math.PI:0);
   const q=theta<a.theta?theta+2*Math.PI:theta;
   return [a.i,b.i,(q-a.theta)/Math.max(1e-15,end-a.theta)];
  });
 };
 const bp=plan(bid),hp=plan(hid),hn=seamNormals(head,hsource);
 return {sync(body){
  yes(body.cornerNormals,'Actual B3 corner normals required for seam normal sync');
  const bn=seamNormals(body,bsource),v=new Float32Array(N*3);
  for(let i=0;i<N;i++){
   const [a,b,t]=bp[i],[c,d,s]=hp[i],w=Math.max(0,Math.min(1,(p[3*i+2]-z0)/(z1-z0)));
   const q=[0,1,2].map(k=>((1-t)*bn[3*a+k]+t*bn[3*b+k])*(1-w)+((1-s)*hn[3*c+k]+s*hn[3*d+k])*w);
   v.set(norm(...q),3*i);
  }
  for(let j=0;j<bid.length;j++)v.set(bn.subarray(3*j,3*j+3),3*bid[j]);
  for(let j=0;j<hid.length;j++)v.set(hn.subarray(3*j,3*j+3),3*hid[j]);
  const co=new Float32Array(n.cornerIndices.length*3);for(let i=0;i<n.cornerIndices.length;i++)co.set(v.subarray(3*n.cornerIndices[i],3*n.cornerIndices[i]+3),3*i);
  return {normals:v,cornerNormals:co,method:'B4 connector mean seam corner-normal cyclic interpolation; direct browser corner representation, Blender custom short encoding not claimed'};
 },diagnose(body,neck,headPose){
  const b=pairedMax(body,bsource,neck,bid),h=pairedMax(headPose,hsource,neck,hid);
  yes(Math.max(b,h)<2e-6,'V2 actual collar seam divergence');
  return {bodyMaxGapM:b,headMaxGapM:h,maxGapM:Math.max(b,h),maxGapMm:1000*Math.max(b,h),bodyPairCount:bid.length,headPairCount:hid.length,source:'B4 approved actual rim pair mapping'};
 }};
}
export async function createIntegratedV2Assembly({catalog,bodyRuntime,v2Bundle,mode='preview'}){
 yes(mode==='preview'||mode==='internal','V2 assembly internal only');
 yes(catalog&&bodyRuntime&&v2Bundle,'Verified R1 body/actual V2 source required');
 const bm=catalog.mesh('body.canonical.v14'),canonical=bodyRuntime.canonical(),nails=catalog.meshes('body.nails.v14');
 yes(bm.signature===BODY_SIG&&eq(bm.positions,canonical.v)&&eq(bm.faceCounts,canonical.faceCounts)&&eq(bm.cornerIndices,canonical.cornerIndices)&&eq(bm.uv,canonical.uv),'Frozen body canonical mismatch');
 const actors=prepareV2Actors(v2Bundle),descriptor=findMapping(v2Bundle);
 yes(actors.get('v2.neck').geometry.signature===descriptor.connectorSignature,'V2 exact connector signature mismatch');
 const neckSync=makeNeckSync(actors,descriptor);
 const registration={mode:'preview',productionReady:false,joined:false,slots:{...catalog.resolveSlots({},{mode:'preview'}).slots,
  head:{id:'v2.head',state:'integrated-static',type:'head'},neck:{id:'v2.neck',state:'integrated-static',type:'neck-interface'},
  eyeL:{id:'v2.eye.l',state:'integrated-static',type:'eye'},eyeR:{id:'v2.eye.r',state:'integrated-static',type:'eye'},oral:{id:'v2.oral',state:'integrated-static',type:'oral'},headMaterial:{id:'HS_Skin_Head',state:'internal-preview',type:'material'}}};
 const neutral=bodyRuntime.evaluate({},{nails:true,normals:true});
 for(const [id,m]of nails)yes(eq(m.positions,neutral.nails[id]),'Frozen nail mismatch');
 const snapshot=()=>clone(registration);
 const synchronizePose=(result,pose)=>{
  const g=result.components.body.geometry;
  yes(eq(g.positions,pose.v??g.positions),'Seam body pose mismatch');
  const c=result.v2Components.find(x=>x.id==='v2.neck');
  if(!c||!g.cornerNormals)return result;
  // Neutral source normals already authored/synchronized in B4, preserve them bit-for-bit.
  if(eq(g.positions,canonical.v))return result;
  Object.assign(c.geometry,neckSync.sync(g));
  return result;
 };
 function evaluate(sliders={},options={}){
  const pose=bodyRuntime.evaluate(sliders,{nails:true,normals:options.normals===true,measurements:options.measurements===true});
  yes(pose.topologySignature===BODY_SIG&&finite(pose.v),'Invalid source B3 pose');
  const bg=geometry(bm,pose.v,pose.normals??null,pose.cornerNormals??null);
  // Preview geometry may omit normal arrays; do not falsely return source body normals.
  if(!pose.normals){bg.normals=undefined;bg.cornerNormals=undefined;}
  const rows=[...actors.values()].map(a=>({...a,geometry:{...a.geometry,positions:translated(a.geometry.positions,pose.h)},worldTranslationM:[0,0,pose.h]}));
  const h=rows.find(x=>x.id==='v2.head'),neck=rows.find(x=>x.id==='v2.neck');
  const metrics=neckSync.diagnose(pose.v,neck.geometry.positions,h.geometry.positions);
  const out={registration:snapshot(),components:{
   body:{id:'body.canonical.v14',canonical:true,geometry:bg,role:'frozen-body-authoritative',normalUpdate:pose.cornerNormals?'B3 authoritative':'preview pending'},
   head:{id:'v2.head',role:'V2 integrated static',canonicalTopologyCandidate:true,localGeometry:h.localGeometry,worldPositions:h.geometry.positions,geometry:h.geometry,worldTransform:{translationM:[0,0,pose.h]},attached:true},
   nails:{id:'body.nails.v14',components:[...nails].map(([id,m])=>({id,geometry:geometry(m,pose.nails[id],eq(m.positions,pose.nails[id])?m.normals:null,eq(m.positions,pose.nails[id])?m.cornerNormals:null)}))},
   eyeL:rows.find(r=>r.id==='v2.eye.l')??null,eyeR:rows.find(r=>r.id==='v2.eye.r')??null,oral:{components:rows.filter(r=>r.id.startsWith('v2.oral.'))},neck,clothing:null,hair:null},
   v2Components:rows,headOffsetLegacyM:pose.h,neck:{...metrics,gaps:{after:{bodyToHeadMapped:{maxMm:metrics.maxGapMm},headToBodyMapped:{maxMm:metrics.maxGapMm}},maxMappedGapDriftFromNeutralMm:metrics.maxGapMm},integrated:true,bridge:{enabled:true,generated:true,reason:'actual B4 collar, no new geometry'},normalSync:pose.cornerNormals?'B4 mapped connector normals':'pending exact normals'},
   materials:{bodyMaterial:'body.material.p23m',bodyTextures:'body.textures.p23m',headMaterial:'HS_Skin_Head',continuity:{status:'B4 procedural head/bridge source; realtime preview approximation, not Blender SSS equivalence',noOldFaceMapAssigned:true}},
   measurements:pose.measurements??null,joined:false,integrated:true,productionReady:false,scope:'P2.3R B5 integrated static independent component V2 internal-only; no weld, rig or new morph'};
  if(pose.cornerNormals)synchronizePose(out,pose);
  return out;
 }
 // Initial exact geometry correspondence before making available to editor.
 const h=actors.get('v2.head'),n=actors.get('v2.neck');const seam=neckSync.diagnose(neutral.v,n.geometry.positions,h.geometry.positions);
 return Object.freeze({snapshot,evaluate,synchronizePose,bodyRuntime,catalog,v2Bundle,actors:()=>new Map(actors),neck:{descriptor,neutral:seam},replaceSlot(){throw Error('V2 verified static slots locked; rebuild from approved Blender master');}});
}
