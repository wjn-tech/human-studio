import {API_VERSION,COORDINATE,describeCapability,listCapabilities} from './registry.mjs'
const object=v=>v!==null&&typeof v==='object'&&!Array.isArray(v)
const scalar=v=>typeof v==='number'&&Number.isFinite(v)
const natural=v=>Number.isSafeInteger(v)&&v>=0
const name=v=>typeof v==='string'&&/^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$/.test(v)
const sha=v=>typeof v==='string'&&/^[0-9a-f]{64}$/.test(v)
const sameCoords=c=>object(c)&&Object.keys(c).length===3&&c.up==='Z'&&c.forward==='-Y'&&c.handedness==='right'
const vec=(v,n)=>Array.isArray(v)&&v.length===n&&v.every(scalar)
function check(ok,path,msg){if(!ok)throw new ContractError(path,msg)}
export class ContractError extends Error{
 constructor(path,msg){super(path+': '+msg);this.name='ContractError';this.path=path;this.code='INVALID_CONTRACT'}
}
function only(v,keys,path){check(object(v),path,'expected object');for(const k of Object.keys(v))check(keys.includes(k),path+'.'+k,'unknown field')}
function text(v,path){check(name(v),path,'invalid stable ID')}
function array(v,path,min=1,max=100000){check(Array.isArray(v)&&v.length>=min&&v.length<=max,path,'invalid list size')}
function vecCheck(v,n,path){check(vec(v,n),path,'expected finite '+n+'-vector')}
function positive(v,path){check(scalar(v)&&v>0,path,'expected positive finite number')}
function bounded(v,a,b,path){check(scalar(v)&&v>=a&&v<=b,path,'outside finite range')}
function unique(arr,key,path){const ids=new Set();for(const x of arr){check(!ids.has(x[key]),path,'duplicate '+key);ids.add(x[key])}}
function triangleRecord(a){const f=a.files?.filter(f=>f.role==='mesh.triangles')??[];return f.length===1&&sha(f[0].sha256)&&natural(f[0].bytes)&&f[0].bytes%12===0?f[0]:null}
function meshReference(asset){const t=triangleRecord(asset);check(asset.topology&&t,asset.id,'mesh topology or triangle manifest absent');return {assetId:asset.id,assetVersion:asset.version,topologySignature:asset.topology.signature,triangleSignature:t.sha256}}
function assetReference(asset){return {assetId:asset.id,assetVersion:asset.version}}
export function createFutureAdapterRegistry(manifest){
 check(manifest?.format==='humanstudio.bundle'&&manifest.version==='1.0.0'&&Array.isArray(manifest.assets),'manifest','requires R1 bundle metadata; actual payload verification belongs to asset loader')
 const map=new Map()
 for(const a of manifest.assets){
  check(name(a.id)&&!map.has(a.id),'manifest','invalid/duplicate asset ID')
  // Snapshot metadata so the caller cannot silently re-point a validated anchor later.
  map.set(a.id,JSON.parse(JSON.stringify(a)))
 }
 const get=(id)=>{const a=map.get(id);check(a,id,'not declared in bundle');return a}
 function checkAsset(ref,expected,path,mesh=true){
  only(ref,mesh?['assetId','assetVersion','topologySignature','triangleSignature']:['assetId','assetVersion'],path)
  check(name(ref.assetId)&&(!expected||ref.assetId===expected),path+'.assetId','unexpected asset ID')
  const a=get(ref.assetId)
  check(ref.assetVersion===a.version,path+'.assetVersion','stale asset version')
  check(a.unit==='m'&&sameCoords(a.coordinateSystem),path,'source coordinate/units incompatible')
  check(a.status!=='interface-only',path,'interface-only asset is not geometry/data')
  if(mesh){
   const t=triangleRecord(a)
   check(a.topology&&sha(a.topology.signature)&&t,path,'mesh topology/triangulation inventory missing')
   check(ref.topologySignature===a.topology.signature,path+'.topologySignature','wrong/stale topology signature')
   check(ref.triangleSignature===t.sha256,path+'.triangleSignature','wrong/stale triangulation signature')
  }
  return a
 }
 function anchor(a,expected,path){
  only(a,['mesh','triangle','barycentric','offsetM'],path)
  const m=checkAsset(a.mesh,expected,path+'.mesh')
  check(natural(a.triangle)&&a.triangle<triangleRecord(m).bytes/12,path+'.triangle','triangle index outside source buffer')
  vecCheck(a.barycentric,3,path+'.barycentric')
  check(a.barycentric.every(x=>x>=0&&x<=1)&&Math.abs(a.barycentric.reduce((x,y)=>x+y,0)-1)<=1e-6,path+'.barycentric','weights must be nonnegative, sum to one')
  if(a.offsetM!==undefined)vecCheck(a.offsetM,3,path+'.offsetM')
 }
 function panels(p,path){
  array(p,path,1,128)
  for(const [i,x] of p.entries()){
   const q=path+'['+i+']';only(x,['id','pointsM'],q);text(x.id,q+'.id')
   array(x.pointsM,q+'.pointsM',3,10000);x.pointsM.forEach((v,j)=>vecCheck(v,2,q+'.pointsM['+j+']'))
  }
  unique(p,'id',path)
  return new Map(p.map(x=>[x.id,x]))
 }
 function seamRows(s,p,path){
  array(s,path,1,24000)
  for(const [i,x] of s.entries()){
   const q=path+'['+i+']';only(x,['id','a','b','strength'],q);text(x.id,q+'.id')
   for(const side of ['a','b']){
    const e=x[side],k=q+'.'+side;only(e,['panelId','edge','start','end'],k);check(p.has(e.panelId),k+'.panelId','unknown panel')
    check(natural(e.edge)&&e.edge<p.get(e.panelId).pointsM.length,k+'.edge','out-of-range edge')
    bounded(e.start,0,1,k+'.start');bounded(e.end,0,1,k+'.end');check(e.start!==e.end,k,'zero-length seam span')
   }
   check(x.a.panelId!==x.b.panelId||x.a.edge!==x.b.edge||x.a.start!==x.b.start||x.a.end!==x.b.end,q,'self seam span')
   bounded(x.strength,0,1,q+'.strength')
  }
  unique(s,'id',path)
 }
 function validate(request){
  only(request,['version','capability','requestId','unit','coordinates','mode','payload'],'request')
  check(request.version===API_VERSION,'version','unsupported future API version')
  const desc=describeCapability(request.capability);check(desc,'capability','unknown capability')
  text(request.requestId,'requestId')
  check(request.unit==='m','unit','requires SI metres (not cm/mm)')
  check(sameCoords(request.coordinates),'coordinates','requires right handed Z-up -Y-forward')
  check(request.mode==='preview','mode','only non-destructive preview contracts; no production/write')
  const p=request.payload,root='payload'
  switch(request.capability){
   case 'face.sculpt':{
    only(p,['head','regionId','deltas'],root);const h=checkAsset(p.head,'head.canonical.v2','payload.head')
    text(p.regionId,'payload.regionId');array(p.deltas,'payload.deltas',1,h.topology.vertexCount)
    for(let i=0;i<p.deltas.length;i++){const d=p.deltas[i],path='payload.deltas['+i+']';only(d,['vertex','deltaM'],path);check(natural(d.vertex)&&d.vertex<h.topology.vertexCount,path+'.vertex','vertex outside head canonical');vecCheck(d.deltaM,3,path+'.deltaM')}
    unique(p.deltas,'vertex','payload.deltas');break
   }
   case 'face.landmark.edit':{
    only(p,['head','targets'],root);checkAsset(p.head,'head.canonical.v2','payload.head');array(p.targets,'payload.targets',1,4096)
    for(const [i,x] of p.targets.entries()){const k='payload.targets['+i+']';only(x,['id','anchor','targetM'],k);text(x.id,k+'.id');anchor(x.anchor,p.head.assetId,k+'.anchor');vecCheck(x.targetM,3,k+'.targetM')}
    unique(p.targets,'id','payload.targets');break
   }
   case 'eye.eyelid.follow':{
    only(p,['head','side','arcs','globe'],root);checkAsset(p.head,'head.canonical.v2','payload.head')
    check(['left','right'].includes(p.side),'payload.side','side must be left/right')
    const keys=['upperOuter','lowerOuter','upperInner','lowerInner'];only(p.arcs,keys,'payload.arcs')
    let n=null
    for(const k of keys){const a=p.arcs[k];array(a,'payload.arcs.'+k,3,256);if(n===null)n=a.length;check(a.length===n,'payload.arcs.'+k,'ordered arcs need same sample count');a.forEach((x,i)=>anchor(x,p.head.assetId,'payload.arcs.'+k+'['+i+']'))}
    only(p.globe,['centerM','radiusM','provisional'],'payload.globe');vecCheck(p.globe.centerM,3,'payload.globe.centerM');positive(p.globe.radiusM,'payload.globe.radiusM');check(p.globe.provisional===true,'payload.globe.provisional','currently only provisional geometry contract')
    break
   }
   case 'skeleton.convert':{
    only(p,['body','head','joints','weights','targetProfile'],root)
    const b=checkAsset(p.body,'body.canonical.v14','payload.body'),h=checkAsset(p.head,'head.canonical.v2','payload.head')
    check(['godot','gltf','generic'].includes(p.targetProfile),'payload.targetProfile','unknown target profile')
    array(p.joints,'payload.joints',1,4096);unique(p.joints,'id','payload.joints')
    const joints=new Map()
    for(const [i,x] of p.joints.entries()){const k='payload.joints['+i+']';only(x,['id','parent','restAffineColumnMajor'],k);text(x.id,k+'.id');check(x.parent===null||joints.has(x.parent),k+'.parent','parent must precede child, no cycle');vecCheck(x.restAffineColumnMajor,16,k+'.restAffineColumnMajor');check(x.restAffineColumnMajor[3]===0&&x.restAffineColumnMajor[7]===0&&x.restAffineColumnMajor[11]===0&&x.restAffineColumnMajor[15]===1,k+'.restAffineColumnMajor','matrix must be affine column-major');joints.set(x.id,x)}
    check([...joints.values()].filter(x=>x.parent===null).length===1,'payload.joints','requires one root')
    array(p.weights,'payload.weights',1,2);const seen=new Set()
    for(const [i,x] of p.weights.entries()){const k='payload.weights['+i+']';only(x,['mesh','vertices'],k);const a=checkAsset(x.mesh,null,k+'.mesh');check([b.id,h.id].includes(a.id)&&!seen.has(a.id),k+'.mesh','must be unique body/head source');seen.add(a.id);array(x.vertices,k+'.vertices',1,a.topology.vertexCount);unique(x.vertices,'vertex',k+'.vertices')
      for(const [j,row] of x.vertices.entries()){const path=k+'.vertices['+j+']';only(row,['vertex','influences'],path);check(natural(row.vertex)&&row.vertex<a.topology.vertexCount,path+'.vertex','invalid vertex');array(row.influences,path+'.influences',1,8);unique(row.influences,'jointId',path+'.influences');let sum=0;for(const z of row.influences){only(z,['jointId','weight'],path+'.influences');check(joints.has(z.jointId),path+'.influences','unknown joint');bounded(z.weight,0,1,path+'.weight');sum+=z.weight}check(Math.abs(sum-1)<1e-6,path+'.influences','weights must sum to one')}
    }
    break
   }
   case 'hair.curves.edit':{
    only(p,['head','provenance','guides'],root);checkAsset(p.head,'head.canonical.v2','payload.head')
    only(p.provenance,['origin','licenseStatus','sourceId'],'payload.provenance');check(p.provenance.origin==='original-user'&&p.provenance.licenseStatus==='internal-review','payload.provenance','only original internal-review guide records, not third-party hair/production license claim');text(p.provenance.sourceId,'payload.provenance.sourceId')
    array(p.guides,'payload.guides',1,10000);unique(p.guides,'id','payload.guides')
    for(const [i,g] of p.guides.entries()){const k='payload.guides['+i+']';only(g,['id','root','pointsM'],k);text(g.id,k+'.id');anchor(g.root,p.head.assetId,k+'.root');array(g.pointsM,k+'.pointsM',2,1024);g.pointsM.forEach((x,j)=>vecCheck(x,3,k+'.pointsM['+j+']'))}
    break
   }
   case 'clothing.pattern.edit':{
    only(p,['body','panels','waistM','waistHeightM'],root);checkAsset(p.body,'body.canonical.v14','payload.body');panels(p.panels,'payload.panels')
    positive(p.waistM,'payload.waistM');positive(p.waistHeightM,'payload.waistHeightM');break
   }
   case 'clothing.seam.edit':{
    only(p,['body','panels','seams'],root);checkAsset(p.body,'body.canonical.v14','payload.body')
    seamRows(p.seams,panels(p.panels,'payload.panels'),'payload.seams');break
   }
   case 'cloth.solve':
   case 'physics.xpbd.solve':{
    const cloth=request.capability==='cloth.solve'
    only(p,cloth?['body','proxy','cloth','constraints','dtS','substeps']:['body','tissueField','proxy','constraints','dtS','substeps'],root)
    const sourceBody=checkAsset(p.body,'body.canonical.v14','payload.body')
    const proxyAsset=checkAsset(p.proxy,null,'payload.proxy');check(proxyAsset.type==='physics'&&proxyAsset.topology.vertexCount<sourceBody.topology.vertexCount&&p.proxy.assetId!==p.body.assetId&&p.proxy.assetId!=='head.canonical.v2','payload.proxy','requires independent lower-resolution physics proxy, not canonical render mesh')
    if(cloth){const clothAsset=checkAsset(p.cloth,null,'payload.cloth');check(clothAsset.type==='clothing','payload.cloth','requires clothing mesh asset type');check(![p.body.assetId,p.proxy.assetId,'head.canonical.v2'].includes(p.cloth.assetId),'payload.cloth','requires independent cloth mesh')}
    else checkAsset(p.tissueField,'body.soft_tissue.v01','payload.tissueField',false)
    positive(p.dtS,'payload.dtS');check(p.dtS<=.2,'payload.dtS','timestep exceeds contract preview safety bound');check(natural(p.substeps)&&p.substeps>=1&&p.substeps<=128,'payload.substeps','invalid substeps')
    array(p.constraints,'payload.constraints',1,100000)
    unique(p.constraints,'id','payload.constraints')
    for(const [i,c] of p.constraints.entries()){const k='payload.constraints['+i+']';only(c,['id','kind','indices','complianceSI','dampingRatio'],k);text(c.id,k+'.id');check(['distance','attachment','volume','collision','seam'].includes(c.kind),k+'.kind','unknown constraint kind');array(c.indices,k+'.indices',1,4);const a=get(cloth?p.cloth.assetId:p.proxy.assetId);check(c.indices.every(x=>natural(x)&&x<a.topology.vertexCount),k+'.indices','index out of declared solver mesh');check(scalar(c.complianceSI)&&c.complianceSI>=0,k+'.complianceSI','nonnegative finite coefficient');bounded(c.dampingRatio,0,1,k+'.dampingRatio')}
    break
   }
  }
  return {valid:true,capability:desc.id,requestId:request.requestId,metadataOnly:true,productionReady:false}
 }
 function invoke(request){
  try{
   const v=validate(request),d=describeCapability(v.capability)
   // Explicit fail-closed. Never dispatch arbitrary callback; no data generation,
   // no writes, no external calls, and no mutation. Valid request is NOT success.
   return {...v,ok:false,code:'INTERFACE_ONLY_UNBOUND',status:d.status,implemented:false,executed:false,result:null,blockers:[...d.blockers]}
  }catch(e){
   if(!(e instanceof ContractError))throw e
   return {ok:false,code:e.code,path:e.path,message:e.message,executed:false,result:null,productionReady:false}
  }
 }
 return Object.freeze({apiVersion:API_VERSION,capabilities:listCapabilities,describe:describeCapability,assetRef:id=>assetReference(get(id)),meshRef:id=>meshReference(get(id)),validate,invoke})
}
export {COORDINATE,API_VERSION,listCapabilities}
