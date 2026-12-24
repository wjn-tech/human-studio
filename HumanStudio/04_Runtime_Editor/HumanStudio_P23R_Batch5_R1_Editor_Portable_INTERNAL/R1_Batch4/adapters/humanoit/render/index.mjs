// Human Studio R1 Batch 4. Audited, asset-independent rendering adapter.
// Upstream source is unchanged under ./upstream; MIT notice preserved there.
import * as THREE from 'three';
import {expand,normals,extent,topology} from './upstream/src/math/mesh.js';
import {makeLight,solidBackdrop,moods} from './upstream/src/studio/rig-light.js';
import {createWire} from './upstream/src/studio/wire.js';
import {receiveSoftbox} from './upstream/src/studio/softbox.js';
export {THREE,moods};
const requireThat=(ok,msg)=>{if(!ok)throw Error(msg);};
const typed=x=>ArrayBuffer.isView(x)&&!(x instanceof DataView);
const finite=x=>{if(!typed(x))return false;for(let i=0;i<x.length;i++)if(!Number.isFinite(x[i]))return false;return true;};
const integer=(x,max)=>typed(x)&&x.every(v=>Number.isInteger(v)&&v>=0&&v<max);
export function toRenderVectors(src){
 requireThat(finite(src)&&src.length%3===0,'Invalid vector stride/value');
 const out=new Float32Array(src.length);
 for(let i=0;i<src.length;i+=3){out[i]=src[i];out[i+1]=src[i+2];out[i+2]=-src[i+1];}
 return out;
}
function stableEdges(counts,corners){
 const uniq=new Set(),out=[];let offset=0;
 for(const n of counts){
   for(let i=0;i<n;i++){
     const a=corners[offset+i], b=corners[offset+(i+1)%n], lo=Math.min(a,b),hi=Math.max(a,b);
     requireThat(lo!==hi,'Degenerate polygon edge');
     const key=lo+':'+hi;
     if(!uniq.has(key)){uniq.add(key);out.push(lo,hi);}
   }
   offset+=n;
 }
 return Uint32Array.from(out);
}
export function validateSource(source){
 const positions=source.v??source.positions,counts=source.faceCounts,corners=source.cornerIndices,triangles=source.triangles,triangleCorners=source.triangleCorners,uv=source.uv;
 requireThat(finite(positions)&&positions.length%3===0&&positions.length>0,'Invalid canonical position buffer');
 const n=positions.length/3;
 requireThat(integer(counts,n+1)&&counts.length>0&&counts.every(x=>x>=3),'Invalid polygon counts');
 requireThat(integer(corners,n)&&counts.reduce((sum,x)=>sum+x,0)===corners.length,'Invalid polygon corner indices/count');
 requireThat(integer(triangles,n)&&triangles.length%3===0&&triangles.length>0,'Invalid triangulation');
 requireThat(integer(triangleCorners,corners.length)&&triangleCorners.length===triangles.length,'Invalid triangle corner map');
 requireThat(finite(uv)&&uv.length===corners.length*2,'Invalid original corner UV');
 const faceOf=new Uint32Array(corners.length);let start=0;
 for(let f=0;f<counts.length;f++){
   const end=start+counts[f];
   requireThat(new Set(corners.subarray(start,end)).size===counts[f],'Repeated polygon vertex');
   faceOf.fill(f,start,end);start=end;
 }
 const triangleFaces=new Uint32Array(triangles.length/3),perFace=new Uint32Array(counts.length);
 for(let i=0;i<triangles.length;i+=3){
   const f=faceOf[triangleCorners[i]];
   requireThat(faceOf[triangleCorners[i+1]]===f&&faceOf[triangleCorners[i+2]]===f,'Triangle crosses canonical polygon');
   for(let j=0;j<3;j++)requireThat(corners[triangleCorners[i+j]]===triangles[i+j],'Triangle corner/canonical mapping mismatch');
   requireThat(new Set(triangles.subarray(i,i+3)).size===3,'Degenerate triangle index');
   triangleFaces[i/3]=f;perFace[f]++;
 }
 requireThat(counts.every((n,f)=>perFace[f]===n-2),'Incomplete or duplicate triangulated face count');
 if(source.triangleFaces)requireThat(source.triangleFaces.length===triangleFaces.length&&source.triangleFaces.every((x,i)=>x===triangleFaces[i]),'Triangle face map mismatch');
 const vertexNormals=source.normals,cornerNormals=source.cornerNormals;
 if(vertexNormals)requireThat(finite(vertexNormals)&&vertexNormals.length===positions.length,'Invalid vertex normals');
 if(cornerNormals)requireThat(finite(cornerNormals)&&cornerNormals.length===corners.length*3,'Invalid corner normals');
 const faceMaterials=source.faceMaterials??source.faceMaterialIndices??null;
 if(faceMaterials)requireThat(integer(faceMaterials,4294967296)&&faceMaterials.length===counts.length,'Invalid face material indices');
 return {positions,counts,corners,triangles,triangleCorners,triangleFaces,uv,vertexNormals,cornerNormals,faceMaterials,n};
}
// Geometry has one render vertex per original polygon corner (not per triangle).
// Canonical IDs remain exact, internal immutable arrays preserve original polygons.
function dynamicBuffers(s,{positions=null,vertexNormals=null,cornerNormals=null,allowGenericNormals=false}={}){
 const v=positions??s.positions;
 requireThat(finite(v)&&v.length===s.positions.length,'Invalid deformed canonical position buffer');
 const yUp=toRenderVectors(v),renderPositions=expand(yUp,s.corners);
 let cn=cornerNormals??s.cornerNormals, vn=vertexNormals??s.vertexNormals;
 let normalMode='authoritative-corner';
 if(positions&&positions!==s.positions&&!cornerNormals&&!vertexNormals){
   requireThat(allowGenericNormals,'Deformed geometry requires updated normals');
   cn=null;vn=null;
 }
 if(vertexNormals&&!cornerNormals)cn=null;
 let renderNormals;
 if(cn){
   requireThat(finite(cn)&&cn.length===s.corners.length*3,'Invalid deformed corner normals');
   renderNormals=toRenderVectors(cn);
 }else if(vn){
   requireThat(finite(vn)&&vn.length===v.length,'Invalid deformed vertex normals');
   normalMode='vertex-expanded';renderNormals=expand(toRenderVectors(vn),s.corners);
 }else{
   requireThat(allowGenericNormals,'Authoritative normals absent; explicit preview fallback required');
   normalMode='generic-area-weighted-preview';renderNormals=expand(normals(yUp,s.triangles),s.corners);
 }
 return {positions:renderPositions,normals:renderNormals,normalMode,canonicalExtent:[extent(yUp,0),extent(yUp,1),extent(yUp,2)]};
}
// B6 fast update: same Float32 conversion and upstream expand/normals as B4,
// but persistent scratch and GPU attributes. Validations finish before mutation.
function rotateInto(src,out,track=false){
 let changed=false;
 for(let i=0;i<src.length;i+=3){
   const x=Math.fround(src[i]),y=Math.fround(src[i+2]),z=Math.fround(-src[i+1]);
   if(track&&(!Object.is(out[i],x)||!Object.is(out[i+1],y)||!Object.is(out[i+2],z)))changed=true;
   out[i]=x;out[i+1]=y;out[i+2]=z;
 }
 return changed;
}
function fixedBounds(geo,canonical,used){
 // Identical Three.js Box3/Sphere formula, traversing each referenced
 // canonical vertex once rather than every duplicate corner.
 const box=geo.boundingBox??=(new THREE.Box3());
 let minX=Infinity,minY=Infinity,minZ=Infinity,maxX=-Infinity,maxY=-Infinity,maxZ=-Infinity;
 for(let k=0;k<used.length;k++){
   const i=3*used[k],x=canonical[i],y=canonical[i+1],z=canonical[i+2];
   minX=Math.min(minX,x);minY=Math.min(minY,y);minZ=Math.min(minZ,z);
   maxX=Math.max(maxX,x);maxY=Math.max(maxY,y);maxZ=Math.max(maxZ,z);
 }
 box.min.set(minX,minY,minZ);box.max.set(maxX,maxY,maxZ);
 const sphere=geo.boundingSphere??=(new THREE.Sphere());
 box.getCenter(sphere.center);
 const {x,y,z}=sphere.center;
 let square=0;
 for(let k=0;k<used.length;k++){
   const i=3*used[k],dx=x-canonical[i],dy=y-canonical[i+1],dz=z-canonical[i+2];
   square=Math.max(square,dx*dx+dy*dy+dz*dz);
 }
 sphere.radius=Math.sqrt(square);
}
function prepareBuffers(s,opts){
 const canonicalIds=Uint32Array.from(s.corners),index=Uint32Array.from(s.triangleCorners);
 return {...dynamicBuffers(s,opts),uv:Float32Array.from(s.uv),canonicalIds,index,polygonCounts:Uint32Array.from(s.counts),canonicalEdges:stableEdges(s.counts,s.corners),triangleFaces:s.triangleFaces,faceMaterials:s.faceMaterials?Uint32Array.from(s.faceMaterials):null};
}
export function buildRenderBuffers(source,opts={}){return prepareBuffers(validateSource(source),opts);}

function groups(geometry,buffers,materials){
 if(!Array.isArray(materials))return;
 requireThat(buffers.faceMaterials&&materials.length>0,'Multi-material render requires source material IDs');
 const {triangleFaces,faceMaterials}=buffers;
 let cur=faceMaterials[triangleFaces[0]],start=0;
 for(let i=0;i<triangleFaces.length;i++){
   const m=faceMaterials[triangleFaces[i]];
   requireThat(m<materials.length,'Material index outside supplied material array');
   if(m!==cur){geometry.addGroup(start*3,(i-start)*3,cur);cur=m;start=i;}
 }
 geometry.addGroup(start*3,(triangleFaces.length-start)*3,cur);
}
function toDenseWire(canonicalIds,edges){
 const map=new Map(),dense=new Uint32Array(canonicalIds.length);
 for(let i=0;i<canonicalIds.length;i++){const id=canonicalIds[i];if(!map.has(id))map.set(id,map.size);dense[i]=map.get(id);}
 const triples=new Uint32Array(edges.length/2*3);
 for(let i=0;i<edges.length;i+=2){
   const a=map.get(edges[i]),b=map.get(edges[i+1]);
   requireThat(a!==undefined&&b!==undefined,'Missing canonical edge donor');
   // Upstream wire helper consumes oriented triples with a<b. An edge-only
   // record (lo,hi,lo) emits exactly one segment, including open boundaries;
   // these records are never mesh triangles. Mixed-polygons keep real edges.
   const lo=Math.min(a,b),hi=Math.max(a,b),j=i/2*3;
   triples[j]=lo;triples[j+1]=hi;triples[j+2]=lo;
 }
 return {dense,triples};
}
const defaultMaterial=()=>new THREE.MeshStandardMaterial({color:0xb5b4b1,roughness:.78,metalness:0});
export function createMeshAdapter(source,{material=null,name='Human Studio mesh',allowGenericNormals=false}={}){
 // Copy first, then validate the private immutable source once. This also
 // ensures a caller-owned buffer cannot be changed after its validation.
 const snapshot=x=>typed(x)?x.slice():x;
 const own={positions:snapshot(source.v??source.positions),faceCounts:snapshot(source.faceCounts),cornerIndices:snapshot(source.cornerIndices),triangles:snapshot(source.triangles),triangleCorners:snapshot(source.triangleCorners),triangleFaces:snapshot(source.triangleFaces),uv:snapshot(source.uv),normals:snapshot(source.normals),cornerNormals:snapshot(source.cornerNormals),faceMaterials:snapshot(source.faceMaterials??source.faceMaterialIndices)};
 const validated=validateSource(own),canonical=validated;
 let buffers=prepareBuffers(validated,{allowGenericNormals});
 const geo=new THREE.BufferGeometry();
 geo.setAttribute('position',new THREE.BufferAttribute(buffers.positions,3).setUsage(THREE.DynamicDrawUsage));
 geo.setAttribute('normal',new THREE.BufferAttribute(buffers.normals,3).setUsage(THREE.DynamicDrawUsage));
 geo.setAttribute('uv',new THREE.BufferAttribute(buffers.uv,2));
 geo.setAttribute('canonicalId',new THREE.BufferAttribute(buffers.canonicalIds,1));
 geo.setIndex(new THREE.BufferAttribute(buffers.index,1));
 const mats=material??defaultMaterial(),ownsMaterial=material===null;
 groups(geo,buffers,mats);
 const wireInput=toDenseWire(buffers.canonicalIds,buffers.canonicalEdges);
 geo.userData.toWelded=wireInput.dense;
 const mesh=new THREE.Mesh(geo,mats);mesh.name=name;mesh.castShadow=true;mesh.receiveShadow=true;
 // Multiple materials need all polygon offset flags updated; pinned wire helper
 // reads a single material, so provide a render-only proxy of its public shape.
 const wireProxy={geometry:geo,material:Array.isArray(mats)?mats[0]:mats};
 const wire=createWire({indices:wireInput.triples},wireProxy);mesh.add(wire.lines);
 geo.computeBoundingBox();geo.computeBoundingSphere();
 const canonicalRotated=toRenderVectors(validated.positions);
 // Lazily allocate only if vertex-normal expansion or generic preview is used.
 let normalScratch=null;
 const used=Uint32Array.from(new Set(validated.corners));
 let disposed=false;
 function update(deformed,opts={}){
   requireThat(!disposed,'Adapter disposed');
   const {v,positions,normals:vn,cornerNormals:cn}=deformed;
   const positionsIn=v??positions;
   requireThat(positionsIn,'Missing deformed geometry');
   requireThat(finite(positionsIn)&&positionsIn.length===validated.positions.length,'Invalid deformed canonical position buffer');
   const allow=opts.allowGenericNormals??allowGenericNormals;
   let corner=cn??validated.cornerNormals,vertex=vn??validated.vertexNormals;
   if(positionsIn!==validated.positions&&!cn&&!vn){
     requireThat(allow,'Deformed geometry requires updated normals');
     corner=null;vertex=null;
   }
   if(vn&&!cn)corner=null;
   let normalMode;
   if(corner){
     requireThat(finite(corner)&&corner.length===validated.corners.length*3,'Invalid deformed corner normals');
     normalMode='authoritative-corner';
   }else if(vertex){
     requireThat(finite(vertex)&&vertex.length===positionsIn.length,'Invalid deformed vertex normals');
     normalMode='vertex-expanded';
   }else{
     requireThat(allow,'Authoritative normals absent; explicit preview fallback required');
     normalMode='generic-area-weighted-preview';
   }
   const changed=rotateInto(positionsIn,canonicalRotated,true);
   if(changed){
     expand(canonicalRotated,validated.corners,geo.attributes.position.array);
     geo.attributes.position.needsUpdate=true;
     fixedBounds(geo,canonicalRotated,used);
     buffers.canonicalExtent=[extent(canonicalRotated,0),extent(canonicalRotated,1),extent(canonicalRotated,2)];
   }
   if(corner){
     // Compare float32 values including signed zero; no GPU re-upload when
     // the authoritative per-corner normal buffer is already identical.
     if(rotateInto(corner,geo.attributes.normal.array,true))geo.attributes.normal.needsUpdate=true;
   }else if(vertex){
     normalScratch??=new Float32Array(canonicalRotated.length);
     rotateInto(vertex,normalScratch);
     expand(normalScratch,validated.corners,geo.attributes.normal.array);
     geo.attributes.normal.needsUpdate=true;
   }else if(changed||buffers.normalMode!==normalMode){
     normalScratch??=new Float32Array(canonicalRotated.length);
     normals(canonicalRotated,validated.triangles,normalScratch);
     expand(normalScratch,validated.corners,geo.attributes.normal.array);
     geo.attributes.normal.needsUpdate=true;
   }
   buffers.normalMode=normalMode;
   return {normalMode,canonicalExtent:buffers.canonicalExtent.map(a=>a.slice())};
 }
 function showWire(visible=true,settings={}){
   requireThat(!disposed,'Adapter disposed');
   wire.update(!!visible,settings);
   if(Array.isArray(mats))for(const m of mats){m.polygonOffset=!!visible;m.polygonOffsetFactor=1;m.polygonOffsetUnits=1.5;}
   return wire.lines;
 }
 function dispose(){
   if(disposed)return;disposed=true;wire.dispose();mesh.removeFromParent();geo.dispose();
   if(ownsMaterial)mats.dispose();
 }
 const describe=()=>({canonicalVertices:canonical.n,polygons:own.faceCounts.length,polygonCorners:own.cornerIndices.length,renderVertices:geo.attributes.position.count,triangles:geo.index.count/3,canonicalEdgeCount:buffers.canonicalEdges.length/2,normalMode:buffers.normalMode,canonicalExtent:buffers.canonicalExtent.map(a=>a.slice())});
 return Object.freeze({mesh,geometry:geo,wire:wire.lines,update,showWire,dispose,describe,canonicalIds:()=>buffers.canonicalIds.slice(),canonicalEdges:()=>buffers.canonicalEdges.slice()});
}
// Pinned generic topology and normals exported only after validation.
// Skinning helper upstream remains unused (no Batch 5 skeletal work).
export function genericMeshDiagnostics(source){
 const s=validateSource(source),pos=toRenderVectors(s.positions);
 return {extent:[extent(pos,0),extent(pos,1),extent(pos,2)],adjacency:topology(s.n,s.triangles),previewNormals:normals(pos,s.triangles)};
}
export function createLightingAdapter(scene,{mood='daylight',settings={}}={}){
 requireThat(scene?.isScene===true,'Three.Scene required');
 const baseline=new Set(scene.children),rig=makeLight(scene),owned=scene.children.filter(c=>!baseline.has(c));
 function setMood(name,next={}){
   requireThat(Object.hasOwn(moods,name),'Unknown lighting mood');
   const safe={...next};
   // Original settings may contain optional flags; no network or asset paths.
   const result=rig.setMood(name,safe),bg=solidBackdrop(safe);
   if(bg)scene.background=new THREE.Color(bg);
   return result;
 }
 setMood(mood,settings);
 return Object.freeze({rig,setMood,dispose(){rig.dispose();for(const child of owned)scene.remove(child);}});
}
// Opt-in pinned shader patch; do not modify global shader chunks.
export function enableSoftboxReceiver(material){
 const prior=material.onBeforeCompile,priorCache=material.customProgramCacheKey.bind(material);
 material.onBeforeCompile=function(shader,renderer){prior?.call(this,shader,renderer);receiveSoftbox(shader);};
 material.customProgramCacheKey=()=>priorCache()+'|humanoit-softbox-r1';material.needsUpdate=true;
 return material;
}
