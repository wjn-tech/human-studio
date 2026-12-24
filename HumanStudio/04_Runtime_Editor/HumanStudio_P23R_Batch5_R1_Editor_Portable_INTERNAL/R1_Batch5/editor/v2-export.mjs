/** Browser GLB output of actual P2.3R B5 independent static assembly.
 * Uses original pinned Three GLTFExporter; source geometry, material slots,
 * canonical/corner IDs and original UV custom channels preserved.
 */
import * as THREE from 'three';
import {GLTFExporter} from 'three/addons/exporters/GLTFExporter.js';
import {makeStaticGeometry} from '../../R1_Batch4/adapters/humanoit/export/static-export.mjs';
import {loadV2Materials,makeActorRenderGeometry} from './v2-render.mjs';
const yes=(ok,m)=>{if(!ok)throw Error(m);};
const sha=async b=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',b)),x=>x.toString(16).padStart(2,'0')).join('');
function normalizedNail(g){
 if(g.cornerNormals)return g;
 const n=new Float64Array(g.positions.length),v=g.positions;
 for(let j=0;j<g.triangles.length;j+=3){const a=3*g.triangles[j],b=3*g.triangles[j+1],c=3*g.triangles[j+2],x=v[b]-v[a],y=v[b+1]-v[a+1],z=v[b+2]-v[a+2],u=v[c]-v[a],w=v[c+1]-v[a+1],t=v[c+2]-v[a+2];const q=[y*t-z*w,z*u-x*t,x*w-y*u];for(const i of [a,b,c])for(let k=0;k<3;k++)n[i+k]+=q[k];}
 for(let i=0;i<n.length;i+=3){const l=Math.hypot(n[i],n[i+1],n[i+2])||1;for(let k=0;k<3;k++)n[i+k]/=l;}
 const cn=new Float32Array(g.cornerIndices.length*3);for(let i=0;i<g.cornerIndices.length;i++)for(let j=0;j<3;j++)cn[3*i+j]=n[3*g.cornerIndices[i]+j];
 return {...g,cornerNormals:cn};
}
async function loadBodyMaterial(body,info,root){
 yes(info?.id==='body.textures.p23m'&&info.compatibility?.bodyUVSHA256==='b49d7285c66d9df79e04d6b5aa3d27e4e088b38d7c426eeb8e865da09e44567a','Original body UV/texture inventory required');
 const tiles=new Map(),uv=body.uv,ix=body.triangleCorners;
 for(let i=0;i<ix.length;i+=3){const a=Math.floor(uv[2*ix[i]]),b=Math.floor(uv[2*ix[i]+1]);for(let j=1;j<3;j++)yes(a===Math.floor(uv[2*ix[i+j]])&&b===Math.floor(uv[2*ix[i+j]+1]),'Body UV cross tile triangle');const t=1001+a+10*b;if(!tiles.has(t))tiles.set(t,{a,b,indices:[]});tiles.get(t).indices.push(ix[i],ix[i+1],ix[i+2]);}
 const materials=[],textures=[],images=[],index=[],groups=[];
 const base=new URL(root,location.href);yes(base.origin===location.origin,'Only local body texture source');
 try{
 for(const [tile,row]of [...tiles].sort((a,b)=>a[0]-b[0])){
  const maps={};
  for(const kind of ['Body_BaseColor','Body_Roughness']){
   const name='body/textures/master/'+kind+'.'+tile+'.png',rec=info.files.find(f=>f.path===name);
   yes(rec,'Missing verified body texture '+name);
   const response=await fetch(new URL(name,base),{redirect:'error'});yes(response.ok,'Body map fetch failed');
   const bytes=new Uint8Array(await response.arrayBuffer());yes(bytes.length===rec.bytes&&await sha(bytes)===rec.sha256,'Body texture checksum mismatch');
   const image=await createImageBitmap(new Blob([bytes],{type:'image/png'}),{imageOrientation:'none',premultiplyAlpha:'none',colorSpaceConversion:'none'});
   const t=new THREE.Texture(image);t.name=name;t.flipY=false;t.colorSpace=kind==='Body_BaseColor'?THREE.SRGBColorSpace:THREE.NoColorSpace;
   t.offset.set(-row.a,row.b);t.wrapS=t.wrapT=THREE.ClampToEdgeWrapping;t.needsUpdate=true;
   images.push(image);textures.push(t);maps[kind]=t;
  }
  groups.push({start:index.length,count:row.indices.length,materialIndex:materials.length});index.push(...row.indices);
  materials.push(new THREE.MeshStandardMaterial({name:'Original body UDIM '+tile+' PBR preview',color:0xffffff,map:maps.Body_BaseColor,roughness:1,roughnessMap:maps.Body_Roughness,metalness:0}));
 }
 return {materials,groups,index:Uint32Array.from(index),dispose(){materials.forEach(x=>x.dispose());textures.forEach(x=>x.dispose());images.forEach(x=>x.close?.());},tileCount:tiles.size};
 }catch(e){materials.forEach(x=>x.dispose());textures.forEach(x=>x.dispose());images.forEach(x=>x.close?.());throw e;}
}
export async function exportV2Components(assembly,{part='full',v2Bundle,bodyTextures,bodyAssetRoot,parameters={},revision=null,isCurrent,download=false}={}){
 yes(assembly?.integrated===true&&assembly.productionReady===false&&assembly.v2Components?.length===20,'Verified final V2 static assembly required');
 yes(part==='full'||part==='head','Unexpected V2 GLB part');
 const current=()=>yes(!isCurrent||isCurrent(),'Export cancelled: pose revision changed');current();
 const mats=await loadV2Materials(v2Bundle,{forExport:true}),scene=new THREE.Scene(),geos=[],owned=[],actorInfo=[];let bodyMat=null;
 scene.name='Human Studio P2.3R Batch5 V2 INTERNAL static components';
 const add=(id,geometry,material,extras={})=>{
   const mesh=new THREE.Mesh(geometry,material);mesh.name=id;mesh.userData={assetId:id,distributionPolicy:'internal-only',...extras};scene.add(mesh);geos.push(geometry);actorInfo.push({id,vertices:geometry.getAttribute('position').count,triangles:geometry.index.count/3,sourceUV:extras.sourceUV??true});
 };
 try{
  if(part==='full'){
   const body=assembly.components.body.geometry;const g=makeStaticGeometry(body);
   bodyMat=await loadBodyMaterial(body,bodyTextures,bodyAssetRoot);g.setIndex(new THREE.BufferAttribute(bodyMat.index,1));g.clearGroups();for(const q of bodyMat.groups)g.addGroup(q.start,q.count,q.materialIndex);
   add('body.canonical.v14',g,bodyMat.materials,{topologySignature:body.signature,sourceUV:true,sourceCanonicalVertices:body.vertexCount,sourceCanonicalFaces:body.faceCount});
   for(const r of assembly.components.nails.components){const n=normalizedNail(r.geometry),g=makeStaticGeometry(n),m=new THREE.MeshStandardMaterial({name:'Nail natural internal PBR',color:new THREE.Color(.42,.26,.22),roughness:.45});owned.push(m);add(r.id,g,m,{topologySignature:n.signature,sourceUV:true,normalSource:r.geometry.cornerNormals?'source':'area-weighted nail preview'});}
  }
  for(const a of assembly.v2Components){
   if(part==='head'&&a.id!=='v2.head')continue;
   // head-only remains independent source local position at approved neutral world;
   // full uses actual evaluated world positions including h.
   const g=part==='head'?{...a.geometry,positions:a.geometry.positions.map((x,i)=>i%3===2?x-assembly.headOffsetLegacyM:x)}:a.geometry;
   const result=makeActorRenderGeometry(a,mats,{forExport:true,geometry:g});
   owned.push(...result.materials);add(a.id,result.geometry,result.materials.length===1?result.materials[0]:result.materials,
     {topologySignature:a.localGeometry.signature,sourceObjectName:a.objectName,sourceMatrixWorld:a.matrixWorld,worldTranslationM:part==='head'?[0,0,0]:a.worldTranslationM,sourceUV:!!a.localGeometry.uv,derivedIrisUV:result.derivedUV,materialSlots:a.materialSlots});
  }
  current();scene.userData={scope:'actual verified V2 static independent components, not welded/rigged; approximate realtime PBR, not Blender procedural shader equivalence; internal-only',poseRevision:revision,parameters,neckGapMm:assembly.neck.maxGapMm,sourceV2ActorCount:assembly.v2Components.length};
  const buffer=await new GLTFExporter().parseAsync(scene,{binary:true,trs:false,onlyVisible:true,maxTextureSize:2048});
  current();const bytes=new Uint8Array(buffer),digest=await sha(buffer);
  const dv=new DataView(buffer);yes(dv.getUint32(0,true)===0x46546c67,'Expected binary glTF');
  const j=JSON.parse(new TextDecoder().decode(bytes.subarray(20,20+dv.getUint32(12,true))));
  yes(j.nodes.filter(n=>n.mesh!==undefined).length===actorInfo.length&&!j.skins&&!j.animations,'Incorrect actual component count in GLB');
  const filename=part==='full'?'HumanStudio_P23R_B5_FULL_V2_STATIC_INTERNAL.glb':'HumanStudio_P23R_B5_HEAD_V2_STATIC_INTERNAL.glb';
  const blob=new Blob([bytes],{type:'model/gltf-binary'});
  if(download){const url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download=filename;a.click();setTimeout(()=>URL.revokeObjectURL(url),60000);}
  return {part,filename,bytes,blob,sha256:digest,byteLength:bytes.length,revision,parameters,componentCount:actorInfo.length,actors:actorInfo,bodyTextureTileCount:bodyMat?.tileCount??0,glbMaterials:j.materials?.length??0,glbImages:j.images?.length??0,scope:scene.userData.scope,downloaded:!!download};
 }finally{for(const g of geos)g.dispose();for(const m of owned)m.dispose();bodyMat?.dispose();mats.dispose();}
}
