/** Independently inspect actual browser-downloaded GLB against assembled authoritative geometry. */
import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {createBodyRuntime} from '../editor/R1_Batch3/runtime/body-runtime.mjs';
import {loadComponentCatalog} from '../editor/R1_Batch4/assembly/component-catalog.mjs';
import {loadV2Bundle,createIntegratedV2Assembly} from '../editor/R1_Batch5/editor/v2-assembly.mjs';
const R=fileURLToPath(new URL('./',import.meta.url)), E=path.resolve(R,'../editor');
const read=(p)=>rel=>fs.readFile(path.resolve(p,rel));
const catalog=await loadComponentCatalog({readFile:read(path.join(E,'R1_input/HumanStudio_R1/assets/bundle')),mode:'internal'});
const bundle=await loadV2Bundle({readFile:read(path.join(E,'V2_assets/v2_bundle')),mode:'internal'});
const model=await createBodyRuntime(read(path.join(E,'R1_Batch3')));
const a=await createIntegratedV2Assembly({catalog,bodyRuntime:model,v2Bundle:bundle,mode:'internal'});
function parse(b){
 assert.equal(b.readUInt32LE(0),0x46546c67);assert.equal(b.readUInt32LE(4),2);assert.equal(b.readUInt32LE(8),b.length);
 const js=b.readUInt32LE(12),json=JSON.parse(b.subarray(20,20+js).toString());let o=20+js;
 assert.equal(b.readUInt32LE(o+4),0x004e4942);return {j:json,data:b.subarray(o+8,o+8+b.readUInt32LE(o))};
}
const size={SCALAR:1,VEC2:2,VEC3:3,VEC4:4},scalar={5126:4,5125:4,5123:2,5121:1,5120:1,5122:2};
function accessor(j,data,id){
 const a=j.accessors[id],v=j.bufferViews[a.bufferView],d=new DataView(data.buffer,data.byteOffset,data.length),n=size[a.type],s=scalar[a.componentType],step=v.byteStride??n*s,start=(v.byteOffset??0)+(a.byteOffset??0);
 const out=new Float64Array(a.count*n);
 for(let i=0;i<a.count;i++)for(let k=0;k<n;k++){const pos=start+i*step+k*s;out[i*n+k]=a.componentType===5126?d.getFloat32(pos,true):a.componentType===5125?d.getUint32(pos,true):a.componentType===5123?d.getUint16(pos,true):a.componentType===5121?d.getUint8(pos):a.componentType===5120?d.getInt8(pos):d.getInt16(pos,true);}
 return out;
}
function key(a,b,c){return a+','+b+','+c}
function counts(g){const t=g.triangleCorners;const m=new Map;for(let i=0;i<t.length;i+=3){let k=key(t[i],t[i+1],t[i+2]);m.set(k,(m.get(k)??0)+1)}return m}
const results=[];
for(const file of process.argv.slice(2)){
 const b=await fs.readFile(file),{j,data}=parse(b),extras=j.scenes[j.scene??0].extras??{};
 assert(!j.skins&&!j.animations);assert.equal(extras.sourceV2ActorCount,20);
 const state=a.evaluate(extras.parameters??{},{normals:true,measurements:true});
 const geos=new Map([['body.canonical.v14',state.components.body.geometry],...state.components.nails.components.map(x=>[x.id,x.geometry]),...state.v2Components.map(x=>[x.id,x.geometry])]);
 const ns=j.nodes.filter(n=>n.mesh!==undefined);assert.equal(ns.length,41);assert.equal(geos.size,41);
 let maxPositionError=0,uvExact=0,meshReports=[];
 const used=new Set;
 for(const node of ns){
  const id=node.extras?.assetId??node.name;assert(geos.has(id),'Unknown exported actor '+id);assert(!used.has(id));used.add(id);
  const g=geos.get(id),mesh=j.meshes[node.mesh],tris=counts(g);
  let samples=0,triCount=0,uvChecked=0,localMaxError=0;
  for(const prim of mesh.primitives){
   const attrs=prim.attributes;assert(attrs._HS_VERTEX_ID!==undefined&&attrs._HS_CORNER_ID!==undefined&&attrs.POSITION!==undefined);
   const pos=accessor(j,data,attrs.POSITION),vi=accessor(j,data,attrs._HS_VERTEX_ID),ci=accessor(j,data,attrs._HS_CORNER_ID),indices=accessor(j,data,prim.indices);
   assert.equal(pos.length,vi.length*3);assert.equal(vi.length,ci.length);
   let u=null,v=null;if(g.uv){assert(attrs._HS_U!==undefined&&attrs._HS_V!==undefined);u=accessor(j,data,attrs._HS_U);v=accessor(j,data,attrs._HS_V);}
   for(let i=0;i<vi.length;i++){
    assert.equal(g.cornerIndices[ci[i]],vi[i],id+' canonical correspondence');
    const xyz=[g.positions[3*vi[i]],g.positions[3*vi[i]+2],-g.positions[3*vi[i]+1]].map(Math.fround);
    for(let k=0;k<3;k++)localMaxError=Math.max(localMaxError,Math.abs(xyz[k]-pos[3*i+k]));
    if(u){assert.equal(u[i],g.uv[2*ci[i]],id+' U');assert.equal(v[i],g.uv[2*ci[i]+1],id+' V');uvChecked++;}
   }
   for(let i=0;i<indices.length;i+=3){
    const k=key(ci[indices[i]],ci[indices[i+1]],ci[indices[i+2]]);assert(tris.get(k)>0,id+' unexpected source triangle '+k);if(tris.get(k)===1)tris.delete(k);else tris.set(k,tris.get(k)-1);triCount++;
   }samples+=vi.length;
  }
  assert.equal(tris.size,0,id+' missing triangle');assert(localMaxError<2e-7,id+' position mismatch '+localMaxError);
  maxPositionError=Math.max(maxPositionError,localMaxError);uvExact+=uvChecked;meshReports.push({id,renderSamples:samples,triangles:triCount,maxFloat32PositionErrorM:localMaxError,originalUVSamplesExact:uvChecked});
 }
 results.push({file:path.basename(file),sha256:createHash('sha256').update(b).digest('hex'),meshCount:ns.length,actualParams:extras.parameters,neckGapMm:extras.neckGapMm,maxPositionErrorM:maxPositionError,originalUVSamplesExact:uvExact,geometryAndWindingExact:true,materials:j.materials.length,images:j.images?.length,actors:meshReports});
}
const out={status:'PASS',exports:results};await fs.writeFile(path.join(R,'Actual_GLTF_Export_Integrity.json'),JSON.stringify(out,null,2));console.log(results.map(({actors,...x})=>x));
