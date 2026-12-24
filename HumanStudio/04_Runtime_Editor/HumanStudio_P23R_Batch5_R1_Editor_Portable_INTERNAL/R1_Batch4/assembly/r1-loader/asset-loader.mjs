// Portable Human Studio bundle verifier. No external dependencies.
const textDecoder = new TextDecoder('utf-8', {fatal:true});
const encoder = new TextEncoder();
const has = (o,k) => Object.hasOwn(o,k);
const object = o => o !== null && typeof o === 'object' && !Array.isArray(o);
const str = x => typeof x === 'string' && x.trim().length > 0;
const natural = x => Number.isSafeInteger(x) && x >= 0;
const assetVersion = x => typeof x === 'string' && /^\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?$/.test(x);
const assetTypes = new Set(['character','head','body','eye','oral','morph','material','texture','landmark','semantic-region','neck-interface','skeleton','skinning','corrective','hair','clothing','physics']);
const version = x => typeof x === 'string' && /^1\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?$/.test(x);
const sha = x => typeof x === 'string' && /^[a-f0-9]{64}$/i.test(x);
function requireThat(ok, message) { if (!ok) throw new Error(message); }
export function confinedPath(path) {
  requireThat(typeof path === 'string' && path.length > 0 &&
    !/[\\%?#:\u0000-\u001f\u007f]/.test(path) &&
    !path.startsWith('/') && path.split('/').every(x=>x!=='' && x!=='.' && x!=='..'),
    'Unsafe relative path: '+String(path));
  return path;
}
export function asBytes(value) {
  if (value instanceof Uint8Array) return value;
  if (value instanceof ArrayBuffer) return new Uint8Array(value);
  if (ArrayBuffer.isView(value)) return new Uint8Array(value.buffer,value.byteOffset,value.byteLength);
  throw new Error('Reader did not return bytes');
}
export async function sha256(bytes) {
  const result = await globalThis.crypto.subtle.digest('SHA-256', asBytes(bytes));
  return Array.from(new Uint8Array(result), x=>x.toString(16).padStart(2,'0')).join('');
}
function json(bytes, context) {
  try { return JSON.parse(textDecoder.decode(bytes)); }
  catch (e) { throw new Error(context+': invalid UTF-8 JSON: '+e.message); }
}
const coordinate = cs => object(cs) && cs.up==='Z' && cs.forward==='-Y' && cs.handedness==='right';
const approvedLicenses = new Set(['cleared','commercial-approved','approved-commercial']);
const interfaceRoles = new Set(['interface','interface-spec','spec','schema','documentation','metadata','report']);
export function validateManifest(m, {mode='internal'}={}) {
  requireThat(['internal','production'].includes(mode),'Unknown mode');
  requireThat(object(m)&&m.format==='humanstudio.bundle'&&m.version==='1.0.0'&&Array.isArray(m.assets)&&m.assets.length>0,'Invalid/unsupported bundle manifest');
  const byId = new Map();
  const allPaths = new Map();
  for(const a of m.assets) {
    requireThat(object(a)&&str(a.id)&&/^[A-Za-z0-9][A-Za-z0-9._-]*$/.test(a.id)&&assetTypes.has(a.type)&&assetVersion(a.version)&&version(a.formatVersion), 'Invalid asset id/type/version/formatVersion');
    requireThat(!byId.has(a.id),'Duplicate asset ID '+a.id);
    requireThat(['available','provisional','interface-only'].includes(a.status),'Invalid status '+a.id);
    requireThat(coordinate(a.coordinateSystem)&&a.unit==='m','Coordinate system/unit mismatch '+a.id);
    requireThat(Array.isArray(a.dependencies)&&a.dependencies.every(str)&&new Set(a.dependencies).size===a.dependencies.length,'Invalid dependencies '+a.id);
    requireThat(Array.isArray(a.files)&&object(a.license)&&str(a.license.status)&&str(a.license.source),'Invalid files/license '+a.id);
    requireThat(a.status==='interface-only'||a.files.length>0,'Missing file inventory '+a.id);
    requireThat(object(a.generator)&&str(a.generator.name)&&str(a.generator.version)&&object(a.compatibility),'Invalid generator/compatibility '+a.id);
    const internalPolicy=a.license.distributionPolicy==='internal-only'||a.compatibility.distributionPolicy==='internal-only'||a.license.internalOnly===true;
    if(!approvedLicenses.has(a.license.status))requireThat(internalPolicy,'Unverified license must be explicitly internal-only '+a.id);
    if(mode==='production'){
      requireThat(a.status==='available','Production mode rejects non-available asset '+a.id);
      requireThat(approvedLicenses.has(a.license.status)&&a.license.commercialUse!==false&&!internalPolicy,'Production mode rejects unapproved license '+a.id);
    }
    const unique = new Set();
    for(const f of a.files){
      requireThat(object(f)&&str(f.role)&&natural(f.bytes)&&sha(f.sha256),'Invalid file record '+a.id);
      confinedPath(f.path);
      requireThat(!unique.has(f.path),'Duplicate file path in '+a.id);
      unique.add(f.path);
      if(allPaths.has(f.path)){
        const previous=allPaths.get(f.path);
        requireThat(previous.sha256.toLowerCase()===f.sha256.toLowerCase()&&previous.bytes===f.bytes,'Conflicting shared file '+f.path);
      }else allPaths.set(f.path,f);
    }
    if(a.status==='interface-only') requireThat(!a.topology&&a.files.every(f=>interfaceRoles.has(f.role)),'Interface-only asset must not supply topology/payload '+a.id);
    if((a.type==='head'||a.type==='body')&&a.status!=='interface-only'){
      requireThat(a.topology,'Missing mandatory mesh topology '+a.id);
      requireThat(a.compatibility.topologyState===(a.type==='body'?'frozen':'provisional'),'Incorrect R1 topology state '+a.id);
      if(a.type==='head')requireThat(a.status==='provisional','R1 head must remain provisional '+a.id);
    }
    if(a.topology){
      const t=a.topology;
      requireThat(str(a.topologyVersion)&&object(t)&&natural(t.vertexCount)&&natural(t.faceCount)&&natural(t.cornerCount)&&sha(t.signature),'Invalid topology metadata '+a.id);
      requireThat(t.vertexCount>0&&t.faceCount>0&&t.cornerCount>=t.faceCount*3,'Degenerate topology metadata '+a.id);
    }
    byId.set(a.id,a);
  }
  const visiting=new Set(), done=new Set();
  function visit(id){
    requireThat(byId.has(id),'Missing dependency '+id);
    requireThat(!visiting.has(id),'Dependency cycle at '+id);
    if(done.has(id)) return;
    visiting.add(id);
    for(const dep of byId.get(id).dependencies) visit(dep);
    visiting.delete(id); done.add(id);
  }
  for(const id of byId.keys()) visit(id);
  for(const a of byId.values()){
    const refs=[a.compatibility.requiredBodyTopologySignature,a.compatibility.topologySignature];
    for(const ref of refs.filter(x=>x!==undefined)){
      requireThat(sha(ref),'Invalid required topology SHA '+a.id);
      const reachable=new Set();
      const collect=id=>{if(reachable.has(id))return;reachable.add(id);for(const d of byId.get(id).dependencies)collect(d);};
      collect(a.id);
      requireThat([...reachable].some(id=>byId.get(id).topology?.signature===ref),'Required topology SHA not present on dependency graph '+a.id);
    }
  }
  return {byId,allPaths,loadOrder:[...done]};
}
function typed(bytes,count,kind,context){
  requireThat(bytes.byteLength===count*4, context+': wrong byte count, expected '+(count*4)+' got '+bytes.byteLength);
  const view=new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength);
  const a=kind==='f32'?new Float32Array(count):new Uint32Array(count);
  for(let i=0;i<count;i++) {
    a[i]=kind==='f32'?view.getFloat32(i*4,true):view.getUint32(i*4,true);
    if(kind==='f32') requireThat(Number.isFinite(a[i]),context+': non-finite value '+i);
  }
  return a;
}
function oneRole(records,role,mandatory=false){
  const f=records.filter(x=>x.role===role);
  requireThat(f.length<=1,'Multiple entries for singleton role '+role);
  if(mandatory)requireThat(f.length===1,'Missing role '+role);
  return f[0];
}
function combine(a,b) { const o=new Uint8Array(a.length+b.length); o.set(a);o.set(b,a.length);return o; }
async function decodeMesh(asset, records, {renderCoordinates=false}={}){
  const any=records.some(x=>x.role.startsWith('mesh.'));
  if(!any) {requireThat(!asset.topology,'Topology metadata without mesh data '+asset.id); return null;}
  requireThat(asset.topology,'Mesh roles without topology metadata '+asset.id);
  const t=asset.topology;
  const C=ctx=>asset.id+' '+ctx;
  const read=(role,count,kind,required=false)=>{
    const f=oneRole(records,role,required);
    return f?typed(f.data,count,kind,C(role)):null;
  };
  const positions=read('mesh.positions',t.vertexCount*3,'f32',true);
  const faceCounts=read('mesh.faceCounts',t.faceCount,'u32',true);
  const cornerIndices=read('mesh.cornerIndices',t.cornerCount,'u32',true);
  let sum=0;
  for(let i=0;i<faceCounts.length;i++){const n=faceCounts[i]; requireThat(n>=3&&n<=t.vertexCount,C('invalid polygon size '+i));sum+=n;}
  requireThat(sum===t.cornerCount,C('face counts disagree with corner count'));
  for(const i of cornerIndices)requireThat(i<t.vertexCount,C('vertex index out of range'));
  // Repeated indices within a face create degenerate connectivity.
  let offset=0;
  for(const n of faceCounts){
    requireThat(new Set(cornerIndices.subarray(offset,offset+n)).size===n,C('duplicate corner in face'));
    offset+=n;
  }
  const signature=await sha256(combine(oneRole(records,'mesh.faceCounts').data,oneRole(records,'mesh.cornerIndices').data));
  requireThat(signature===t.signature.toLowerCase(),C('topology SHA-256 mismatch'));
  const uv=read('mesh.uv',t.cornerCount*2,'f32');
  const normals=read('mesh.normals',t.vertexCount*3,'f32');
  const cornerNormals=read('mesh.cornerNormals',t.cornerCount*3,'f32');
  const tangents=read('mesh.tangents',t.cornerCount*4,'f32');
  const fm=read('mesh.faceMaterials',t.faceCount,'u32');
  const fmi=read('mesh.faceMaterialIndices',t.faceCount,'u32');
  if(fm&&fmi)requireThat(fm.every((x,i)=>x===fmi[i]),C('conflicting face material aliases'));
  const faceMaterials=fm??fmi;
  const faceSmoothFile=oneRole(records,'mesh.faceSmooth');
  const faceSmooth=faceSmoothFile?.data??null;
  if(faceSmooth)requireThat(faceSmooth.length===t.faceCount&&faceSmooth.every(x=>x===0||x===1),C('invalid faceSmooth array'));
  const trifile=oneRole(records,'mesh.triangles');
  let triangles=null;
  if(trifile){
    requireThat(trifile.data.length%12===0,C('triangle buffer stride mismatch'));
    triangles=typed(trifile.data,trifile.data.length/4,'u32',C('mesh.triangles'));
    for(const i of triangles) requireThat(i<t.vertexCount,C('triangle vertex index out of range'));
    for(let i=0;i<triangles.length;i+=3) requireThat(new Set(triangles.subarray(i,i+3)).size===3,C('degenerate triangle indices'));
  }
    const triangleCorners=read('mesh.triangleCorners',triangles?.length??0,'u32');
  const triangleFaces=read('mesh.triangleFaces',(triangles?.length??0)/3,'u32');
  if(triangleCorners||triangleFaces) requireThat(triangles,C('triangle metadata without triangle geometry'));
  if(triangleCorners){
    for(let i=0;i<triangleCorners.length;i++) requireThat(triangleCorners[i]<t.cornerCount&&cornerIndices[triangleCorners[i]]===triangles[i],C('triangle corner/vertex mapping mismatch'));
  }
  if(triangleFaces){
    const starts=new Uint32Array(t.faceCount+1);
    for(let i=0;i<t.faceCount;i++)starts[i+1]=starts[i]+faceCounts[i];
    for(let i=0;i<triangleFaces.length;i++){
      const f=triangleFaces[i];
      requireThat(f<t.faceCount,C('triangle face index out of range'));
      if(triangleCorners)for(let j=0;j<3;j++){const c=triangleCorners[i*3+j];requireThat(c>=starts[f]&&c<starts[f+1],C('triangle corner outside mapped face'));}
    }
  }
    const specFile=oneRole(records,'mesh.spec');
  const meshSpec=specFile?json(specFile.data,specFile.path):null;
  const attributes=new Map();
  if(meshSpec){
    for(const key of ['vertexCount','faceCount','cornerCount','signature'])requireThat(meshSpec[key]===t[key],C('mesh spec disagrees with topology '+key));
    if(meshSpec.triangleCount!==undefined&&triangles)requireThat(meshSpec.triangleCount===triangles.length/3,C('spec triangle count mismatch'));
    if(faceMaterials&&Array.isArray(meshSpec.materials)&&meshSpec.materials.length>0)requireThat(faceMaterials.every(i=>i<meshSpec.materials.length),C('face material out of range'));
    for(const [name,a] of Object.entries(meshSpec.attributes??{})){
      requireThat(object(a)&&str(a.path)&&natural(a.count)&&natural(a.width)&&a.width>0,C('invalid attribute metadata '+name));
      const domainCount={POINT:t.vertexCount,FACE:t.faceCount,CORNER:t.cornerCount}[a.domain];
      requireThat(domainCount!==undefined&&a.count===domainCount,C('attribute domain count mismatch '+name));
      const af=records.find(x=>x.path===a.path&&x.role==='mesh.attribute');
      requireThat(af&&af.data.length===a.count*a.width*4,C('missing or malformed attribute '+name));
      const count=a.count*a.width;
      if(a.dtype==='<f4')attributes.set(name,typed(af.data,count,'f32',C('attribute '+name)));
      else if(a.dtype==='<i4'){
        const arr=new Int32Array(count),view=new DataView(af.data.buffer,af.data.byteOffset,af.data.byteLength);
        for(let i=0;i<count;i++)arr[i]=view.getInt32(i*4,true);
        attributes.set(name,arr);
      }else throw new Error(C('unsupported attribute type '+name));
    }
    for(const af of records.filter(x=>x.role==='mesh.attribute'))requireThat(Object.values(meshSpec.attributes??{}).some(a=>a.path===af.path),C('unlisted attribute '+af.path));
  }
  const groupFile=oneRole(records,'mesh.vertexGroups');
  const vertexGroups=groupFile?json(groupFile.data,groupFile.path):null;
  if(vertexGroups){
    requireThat(object(vertexGroups),C('invalid vertex groups'));
    for(const [name,rows] of Object.entries(vertexGroups)){
      requireThat(Array.isArray(rows)&&rows.every(r=>Array.isArray(r)&&r.length===2&&natural(r[0])&&r[0]<t.vertexCount&&typeof r[1]==='number'&&Number.isFinite(r[1])&&r[1]>=0&&r[1]<=1),C('invalid vertex group '+name));
    }
  }
  const mesh={positions,faceCounts,cornerIndices,uv,normals,cornerNormals,tangents,triangles,triangleCorners,triangleFaces,faceMaterials,faceSmooth,meshSpec,attributes,vertexGroups,signature,vertexCount:t.vertexCount,faceCount:t.faceCount,cornerCount:t.cornerCount};
  if(renderCoordinates){
    mesh.renderPositions=toYUp(positions);
    if(normals)mesh.renderNormals=toYUp(normals);
    if(cornerNormals)mesh.renderCornerNormals=toYUp(cornerNormals);
    if(tangents){const a=new Float32Array(tangents.length);for(let i=0;i<a.length;i+=4){a[i]=tangents[i];a[i+1]=tangents[i+2];a[i+2]=-tangents[i+1];a[i+3]=tangents[i+3];}mesh.renderTangents=a;}
  }
  return mesh;
}
async function decodeComponents(a,records,options){
  records=records.map(f=>f.role.startsWith('nail.mesh.')?{...f,role:f.role.slice(5)}:f);
  if(a.topology || !records.some(f=>f.role.startsWith('mesh.')))return {mesh:await decodeMesh(a,records,options),components:new Map()};
  const specs=records.filter(f=>f.role==='mesh.spec');
  requireThat(specs.length>0,'Mesh payload without topology or component specifications '+a.id);
  const components=new Map(), consumed=new Set();
  for(const f of specs){
    const base=f.path.slice(0,f.path.lastIndexOf('/')+1);
    requireThat(base.length>0,'Component mesh.spec requires distinct directory '+f.path);
    const members=records.filter(x=>x.path.slice(0,x.path.lastIndexOf('/')+1)===base&&x.role.startsWith('mesh.'));
    const t=json(f.data,f.path);
    requireThat(natural(t.vertexCount)&&t.vertexCount>0&&natural(t.faceCount)&&t.faceCount>0&&natural(t.cornerCount)&&t.cornerCount>=3*t.faceCount&&sha(t.signature),'Invalid component topology '+f.path);
    const id=t.objectName??base;
    requireThat(!components.has(id),'Duplicate component id '+id);
    components.set(id,await decodeMesh({...a,id:a.id+'/'+id,topology:t},members,options));
    for(const m of members){requireThat(!consumed.has(m.path),'Ambiguous component path '+m.path);consumed.add(m.path);}
  }
  for(const f of records.filter(x=>x.role.startsWith('mesh.')))requireThat(consumed.has(f.path),'Undeclared mesh component resource '+f.path);
  return {mesh:null,components};
}
export function toYUp(a){
  requireThat(a.length%3===0,'Vector stride mismatch');
  const o=new Float32Array(a.length);
  // RH Z-up/-Y-forward to RH Y-up/+Z-forward. Rotation only, preserving winding.
  for(let i=0;i<a.length;i+=3){o[i]=a[i];o[i+1]=a[i+2];o[i+2]=-a[i+1];}
  return o;
}
export async function loadBundle({manifest,readFile,mode='internal',renderCoordinates=false}){
  requireThat(typeof readFile==='function','readFile callback required');
  if(!manifest)manifest=json(asBytes(await readFile('manifest.json')),'manifest.json');
  const {byId,allPaths,loadOrder}=validateManifest(manifest,{mode});
  // R1 B6: bounded parallel READ of independently hash-bound payloads. Do not
  // parse or expose any asset until EVERY declared byte count and SHA passes.
  // Result Map ordering is the original manifest order regardless of IO order.
  const entries=[...allPaths], verified=new Array(entries.length);
  let next=0, failed=null;
  async function worker(){
    while(!failed){
      const i=next++; if(i>=entries.length)return;
      const [path,f]=entries[i];
      try{
        let bytes;
        try{bytes=asBytes(await readFile(path));}catch(e){throw new Error('Missing/unreadable resource '+path+': '+e.message);}
        requireThat(bytes.byteLength===f.bytes,'Byte size mismatch '+path);
        requireThat(await sha256(bytes)===f.sha256.toLowerCase(),'SHA-256 mismatch '+path);
        verified[i]=bytes;
      }catch(e){if(!failed)failed=e;return;}
    }
  }
  await Promise.all(Array.from({length:Math.min(6,entries.length)},worker));
  if(failed)throw failed;
  const files=new Map(entries.map(([path],i)=>[path,verified[i]]));
  const assets=new Map();
  for(const id of loadOrder){
    const a=byId.get(id);
    const records=a.files.map(f=>({...f,data:files.get(f.path)}));
    // Keep NPZ opaque and byte-exact. JSON metadata is parsed, preserving raw bytes.
    const metadata=new Map(records.filter(f=>f.path.toLowerCase().endsWith('.json')).map(f=>[f.path,json(f.data,f.path)]));
    const binary=new Map(records.filter(f=>!f.path.toLowerCase().endsWith('.json')).map(f=>[f.path,f.data]));
    assets.set(id,{asset:a,records,metadata,binary,...await decodeComponents(a,records,{renderCoordinates}),licenseInternalOnly:!approvedLicenses.has(a.license.status)||a.license.internalOnly===true||a.license.commercialUse===false||a.license.distributionPolicy==='internal-only'||a.compatibility.distributionPolicy==='internal-only'});
  }
  return {manifest,assets,loadOrder,mode,totalFiles:files.size,totalBytes:[...files.values()].reduce((n,b)=>n+b.length,0)};
}
export async function loadBrowserBundle(baseURL,options={}){
  const base=new URL(baseURL,globalThis.location?.href);
  requireThat(['http:','https:'].includes(base.protocol),'Browser bundles must use HTTP(S)');
  if(!base.pathname.endsWith('/'))base.pathname+='/';
  base.hash='';base.search='';
  return loadBundle({...options,readFile:async path=>{
    confinedPath(path);
    const target=new URL(path.split('/').map(encodeURIComponent).join('/'),base);
    requireThat(target.origin===base.origin&&target.pathname.startsWith(base.pathname),'Path escapes browser bundle root');
    const response=await fetch(target,{redirect:'error',credentials:'same-origin'});
    requireThat(response.ok,'HTTP '+response.status);
    return new Uint8Array(await response.arrayBuffer());
  }});
}
