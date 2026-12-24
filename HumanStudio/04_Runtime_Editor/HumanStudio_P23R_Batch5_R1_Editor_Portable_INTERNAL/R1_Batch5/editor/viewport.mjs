// R1 Batch 5 editor viewport: prior validated B3 geometry and B4 audited rendering.
import {THREE,createMeshAdapter,createLightingAdapter} from '../../R1_Batch4/adapters/humanoit/render/index.mjs';
import {createV2Meshes,loadV2Materials} from './v2-render.mjs';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
const requireThat=(ok,message)=>{if(!ok)throw new Error(message);};
const finite=(x,n)=>{if(!ArrayBuffer.isView(x)||x.length!==n)return false;for(let i=0;i<x.length;i++)if(!Number.isFinite(x[i]))return false;return true;};
const same=(a,b)=>{if(a.length!==b.length)return false;for(let i=0;i<a.length;i++)if(a[i]!==b[i])return false;return true;};
const BODY_SIG='4ed7f336dfc2ead62942bc4b8409ace649f1ccfd2c03d9d71219080ce53c685a';
const UV_SIG='b49d7285c66d9df79e04d6b5aa3d27e4e088b38d7c426eeb8e865da09e44567a';
const HEAD_SIG='a72874d42279a14406eeb39f4dc893227436410054674788300fd745b436edc8';
const modes=['gray','realistic','wire'];
const tiles=Array.from({length:11},(_,i)=>1001+i);
const sources=new Set(['Body_BaseColor','Body_Roughness']);
const decoder=new TextDecoder();
const sha=async bytes=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),x=>x.toString(16).padStart(2,'0')).join('');
const bytesLE=array=>{const b=new Uint8Array(array.length*4),d=new DataView(b.buffer);for(let i=0;i<array.length;i++)d.setFloat32(i*4,array[i],true);return b;};
export const VIEWPORT_CAVEATS=Object.freeze({
 body:'Standard body and accepted parameters; materials preview',
 head:'P2.3R Batch4 Actual V2 Independent components such as neck and eye; no facial parameters available as body heights/Skeleton。',
 nails:'20 A single real piece of film from the B3 gravity carrier; modified line of the diamond is geometrically previewed。',
 coverage:'The neutral training suit is a colour mask for the visual eye, not a cut, clothing geometry, simulation or exportable asset.。',
 realistic:'Real P2.3M Body Base Color / Roughness UDIM A poster. Three.js Preview;different Blender Raw skin material/SSS/Offset。V2 Use the author ’ s material slot, regional colour and the blue grey iris in real time PBR Approximation, not equal Blender SSS。',
 license:'Internal R & D preview; asset authorization not formally cleared and export as commercial production prohibited。',
});
function previewMat(color=0xbcb9b5){return new THREE.MeshStandardMaterial({color,roughness:.77,metalness:0});}
function applyCoverage(material,uniform){
 const before=material.onBeforeCompile;
 material.onBeforeCompile=function(shader,renderer){
   before?.call(this,shader,renderer);
   shader.uniforms.hsCoverage=uniform;
   shader.vertexShader='attribute vec3 hsRestPosition; varying vec3 hsRest;\n'+shader.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nhsRest=hsRestPosition;');
   shader.fragmentShader='uniform float hsCoverage; varying vec3 hsRest;\n'+shader.fragmentShader.replace('#include <color_fragment>',`#include <color_fragment>
    float ax=abs(hsRest.x), z=hsRest.y;
    float torso=smoothstep(.978,.988,z)*(1.-smoothstep(1.366,1.382,z))*(1.-smoothstep(.162,.186,ax));
    float straps=smoothstep(.052,.062,ax)*(1.-smoothstep(.117,.130,ax))*smoothstep(1.322,1.337,z)*(1.-smoothstep(1.430,1.444,z));
    float shorts=smoothstep(.682,.705,z)*(1.-smoothstep(1.020,1.039,z))*(1.-smoothstep(.214,.240,ax));
    float coverage=clamp(max(max(torso,straps),shorts)*hsCoverage,0.,1.);
    diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.115,.135,.165),coverage);
   `);
 };
 material.customProgramCacheKey=()=> 'HS-B5-display-coverage-v1';
 material.needsUpdate=true;
 return material;
}
function udimPlan(source){
 const byTile=new Map(tiles.map(t=>[t,[]]));
 const uv=source.uv,ix=source.triangleCorners;
 for(let i=0;i<ix.length;i+=3){
   let u,v;
   for(let j=0;j<3;j++){
     const k=2*ix[i+j],a=Math.floor(uv[k]),b=Math.floor(uv[k+1]);
     if(j===0){u=a;v=b;}else requireThat(a===u&&b===v,'Cross-UDIM triangle requires a separate validated remap');
   }
   const tile=1001+u+v*10;
   requireThat(byTile.has(tile),'Unrecognized body UV tile');
   byTile.get(tile).push(ix[i],ix[i+1],ix[i+2]);
 }
 const index=new Uint32Array(ix.length),groups=[];let offset=0;
 for(const [tile,list]of byTile){index.set(list,offset);groups.push({tile,start:offset,count:list.length});offset+=list.length;}
 requireThat(offset===ix.length,'Triangle material coverage mismatch');
 return {index,groups};
}
async function textureBytes(record,assetRoot){
 if(record.data instanceof Uint8Array)return record.data;
 if(record.data instanceof ArrayBuffer)return new Uint8Array(record.data);
 requireThat(assetRoot,'Asset root unavailable');
 requireThat(/^body\/textures\/master\/Body_(BaseColor|Roughness)\.10\d\d\.png$/.test(record.path),'Unexpected texture path');
 const base=new URL(assetRoot,location.href);requireThat(base.origin===location.origin,'Texture preview is local same-origin only');if(!base.pathname.endsWith('/'))base.pathname+='/';
 const url=new URL(record.path,base);
 requireThat(url.origin===base.origin&&url.pathname.startsWith(base.pathname),'Asset URL outside bundle');
 const response=await fetch(url,{redirect:'error',credentials:'same-origin'});
 requireThat(response.ok,'Texture fetch failed '+record.path);
 return new Uint8Array(await response.arrayBuffer());
}
async function loadVerifiedTexture(record,tile,kind,assetRoot){
 const b=await textureBytes(record,assetRoot);
 requireThat(b.length===record.bytes&&await sha(b)===record.sha256,'Texture SHA/length mismatch '+record.path);
 // Decode as ImageBitmap: Three does not use Texture.flipY for ImageBitmap;
 // imageOrientation flipY matches ordinary PNG TextureLoader semantics.
 const image=await createImageBitmap(new Blob([b],{type:'image/png'}),{imageOrientation:'flipY',premultiplyAlpha:'none',colorSpaceConversion:'none'});
 requireThat(image.width===2048&&image.height===2048,'Unexpected source texture resolution '+record.path);
 const t=new THREE.Texture(image);
 t.name=record.path;t.flipY=false;t.colorSpace=kind==='Body_BaseColor'?THREE.SRGBColorSpace:THREE.NoColorSpace;
 const code=tile-1001;t.offset.set(-(code%10),-Math.floor(code/10));
 t.wrapS=t.wrapT=THREE.ClampToEdgeWrapping;t.generateMipmaps=true;t.needsUpdate=true;
 return t;
}
function disposeTextures(list){for(const t of list){t.dispose();t.image?.close?.();}}
async function loadRealistic(source,bodyTextures,assetRoot,coverage){
 const meta=bodyTextures?.asset??bodyTextures;
 requireThat(meta?.id==='body.textures.p23m'&&meta.compatibility?.bodyUVSHA256===UV_SIG&&meta.compatibility?.legacyFaceMapsArchivedNotAssigned===true,'Unverified P2.3M body texture inventory');
 requireThat(await sha(bytesLE(source.uv))===UV_SIG,'Body UV incompatible with archived texture maps');
 const list=bodyTextures.records??meta.files;
 const plan=udimPlan(source),textures=[],materials=[];
 try{
   // Sequential decode bounded memory; no legacy face maps or arbitrary texture access.
   for(const tile of tiles){
     const maps={};
     for(const kind of sources){
       const path='body/textures/master/'+kind+'.'+tile+'.png';
       const r=list.find(f=>f.path===path&&f.role==='texture.body');
       requireThat(r,'Missing expected map '+path);
       maps[kind]=await loadVerifiedTexture(r,tile,kind,assetRoot);textures.push(maps[kind]);
     }
     const mat=applyCoverage(new THREE.MeshStandardMaterial({color:0xffffff,map:maps.Body_BaseColor,roughness:1,roughnessMap:maps.Body_Roughness,metalness:0}),coverage);
     materials.push(mat);
   }
   return {plan,textures,materials,tiles:tiles.slice(),mapCount:textures.length};
 }catch(e){materials.forEach(m=>m.dispose());disposeTextures(textures);throw e;}
}
function sourceLayout(model,headSource,nailSources){
 const body=model.canonical();
 requireThat(body.topology?.signature===BODY_SIG,'Wrong canonical body topology');
 requireThat(headSource?.signature===HEAD_SIG,'Wrong V2 provisional head topology');
 const nails=nailSources instanceof Map?nailSources:new Map(Object.entries(nailSources??{}));
 requireThat(nails.size===20,'Exactly 20 verified independent nail components required');
 return {body,head:headSource,nails};
}
function unpackPose(result){
 if(result?.components?.body){
   const c=result.components;
   return {v:c.body.geometry.positions,normals:c.body.geometry.normals,cornerNormals:c.body.geometry.cornerNormals,nails:Object.fromEntries(c.nails.components.map(n=>[n.id,n.geometry.positions])),h:result.headOffsetLegacyM,topologySignature:c.body.geometry.signature};
 }
 return result;
}
export async function createViewport({container,model,headSource,nailSources,bodyTextures=null,assetRoot=null,coverage=true,v2Actors=null,v2Bundle=null}={}){
 requireThat(container?.appendChild&&model?.evaluate,'Viewport container and authoritative body runtime required');
 const source=sourceLayout(model,headSource,nailSources);
 const renderer=new THREE.WebGLRenderer({antialias:true,alpha:false,preserveDrawingBuffer:true});
 renderer.setPixelRatio(Math.min(window.devicePixelRatio??1,1.5));renderer.outputColorSpace=THREE.SRGBColorSpace;
 renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=1;renderer.shadowMap.enabled=false;
 renderer.domElement.className='hs-viewport-canvas';renderer.domElement.tabIndex=0;renderer.domElement.setAttribute('aria-label','Person preview, drag rotation, right-key smoothing, roller scaling');
 container.replaceChildren(renderer.domElement);
 const scene=new THREE.Scene();scene.background=new THREE.Color(0x333a46);
 const light=createLightingAdapter(scene,{mood:'daylight'});
 const cUniform={value:coverage?1:0},gray=applyCoverage(previewMat(),cUniform),headMaterial=previewMat(0xbbbab8),nailMaterial=previewMat(0x898785);
 const body=createMeshAdapter(source.body,{material:gray,name:'Frozen Body v14'});
 body.geometry.setAttribute('hsRestPosition',new THREE.BufferAttribute(body.geometry.attributes.position.array.slice(),3));
 const head=v2Actors?null:createMeshAdapter(source.head,{material:headMaterial,name:'V2 provisional head'});
 const v2=v2Actors?createV2Meshes(v2Actors,await loadV2Materials(v2Bundle)):null;
 const nails=new Map(),lastNailPositions=new Map();
 for(const [id,s]of source.nails){nails.set(id,createMeshAdapter(s,{material:nailMaterial,name:id,allowGenericNormals:true}));lastNailPositions.set(id,new Float64Array(s.positions));}
 scene.add(body.mesh,...(v2?v2.meshes:[head.mesh]),...[...nails.values()].map(n=>n.mesh));
 const perspective=new THREE.PerspectiveCamera(35,1,.015,50),ortho=new THREE.OrthographicCamera(-1,1,1,-1,.015,50);
 let camera=ortho,controls=null,raf=0,disposed=false,view='front',mode='gray',modeRequest=0,realistic=null,loading=null,revision=-1,preview=false,headOffset=0,coverageEnabled=!!coverage,realisticError=null;
 let visible={body:true,head:true,nails:true},lastSize={width:1,height:1},lastFit=1;
 const originalIndex=body.geometry.index.array.slice();
 function schedule(){if(disposed||raf)return;raf=requestAnimationFrame(()=>{raf=0;draw();});}
 function draw(){if(disposed)return;controls?.update();renderer.render(scene,camera);}
 function bindControls(){
   controls?.dispose();controls=new OrbitControls(camera,renderer.domElement);
   controls.enableDamping=false;controls.enablePan=true;controls.enableRotate=true;controls.enableZoom=true;
   controls.minDistance=.15;controls.maxDistance=12;controls.minZoom=.3;controls.maxZoom=12;
   controls.addEventListener('change',schedule);
 }
 function resize(){
   const r=container.getBoundingClientRect();const width=Math.max(1,Math.round(r.width)),height=Math.max(1,Math.round(r.height));
   if(lastSize.width!==width||lastSize.height!==height){renderer.setSize(width,height,false);lastSize={width,height};}
   const aspect=width/height;perspective.aspect=aspect;perspective.updateProjectionMatrix();
   ortho.left=-lastFit*aspect;ortho.right=lastFit*aspect;ortho.top=lastFit;ortho.bottom=-lastFit;ortho.updateProjectionMatrix();
   schedule();
 }
 const ro=new ResizeObserver(resize);ro.observe(container);resize();
 function bounds(){
   const b=new THREE.Box3();
   for(const a of [body,...(v2?[...v2.map.values()]:[head]),...nails.values()])if(a.mesh.visible){a.mesh.updateWorldMatrix(true,true);b.union(new THREE.Box3().setFromObject(a.mesh));}
   return b.isEmpty()?new THREE.Box3(new THREE.Vector3(-.1,0,-.1),new THREE.Vector3(.1,1.7,.1)):b;
 }
 const directions={front:[0,0,1],left:[1,0,0],right:[-1,0,0],back:[0,0,-1],perspective:[.72,.25,1],'three-quarter':[.72,.25,1]};
 function fit(){
   const b=bounds(),center=b.getCenter(new THREE.Vector3()),size=b.getSize(new THREE.Vector3()),aspect=lastSize.width/lastSize.height;
   const dir=new THREE.Vector3(...directions[view]).normalize();
   let width=view==='left'||view==='right'?size.z:size.x;
   if(view==='perspective'||view==='three-quarter')width=Math.max(size.x,size.z);
   lastFit=Math.max(size.y*.5,width/(2*aspect),.09)*1.13;
   camera.zoom=1;
   const radius=Math.max(.2,size.length()/2);
   const distance=camera.isPerspectiveCamera?Math.max(radius*2.5,lastFit/Math.tan(THREE.MathUtils.degToRad(camera.fov*.5))):Math.max(3,radius*4);
   camera.position.copy(center).addScaledVector(dir,distance);camera.up.set(0,1,0);camera.lookAt(center);
   controls.target.copy(center);controls.update();
   resize();draw();return {center:center.toArray(),size:size.toArray(),view};
 }
 function setView(which){
   requireThat(Object.hasOwn(directions,which),'Unknown camera view '+which);
   view=which;const next=which==='perspective'?perspective:ortho;
   if(next!==camera||!controls){camera=next;bindControls();}
   return fit();
 }
 function setVisibility(next={}){
   if(Object.hasOwn(next,'coverage')){setCoverage(next.coverage);next={...next};delete next.coverage;}
   for(const k of Object.keys(next)){requireThat(Object.hasOwn(visible,k)&&typeof next[k]==='boolean','Invalid visibility key/value '+k);}
   visible={...visible,...next};
   body.mesh.visible=visible.body;if(v2){for(const x of v2.map.values())x.mesh.visible=visible.head;}else head.mesh.visible=visible.head;
   for(const a of nails.values())a.mesh.visible=visible.body&&visible.nails;
   return fit();
 }
 function setCoverage(value){requireThat(typeof value==='boolean','Coverage must be boolean');coverageEnabled=value;cUniform.value=value?1:0;schedule();}
 function applyMode(next){
   body.showWire(next==='wire',{opacity:30,color:0x253247});if(v2)v2.setMode(next);else head.showWire(next==='wire',{opacity:35,color:0x253247});
   body.geometry.clearGroups();
   if(next==='realistic'){
     body.geometry.setIndex(new THREE.BufferAttribute(realistic.plan.index,1));
     for(let i=0;i<realistic.plan.groups.length;i++){const g=realistic.plan.groups[i];body.geometry.addGroup(g.start,g.count,i);}
     body.mesh.material=realistic.materials;
   }else{
     body.geometry.setIndex(new THREE.BufferAttribute(originalIndex,1));body.mesh.material=gray;
   }
   for(const a of nails.values())a.showWire(false);
   mode=next;schedule();
 }
 async function setMode(next){
   if(next==='skin')next='realistic';
   requireThat(modes.includes(next),'Unknown display mode '+next);
   const request=++modeRequest;
   if(next==='realistic'&&!realistic){
     try{
       if(!loading)loading=loadRealistic(source.body,bodyTextures,assetRoot,cUniform);
       const loaded=await loading;
       if(disposed){loaded.materials.forEach(m=>m.dispose());disposeTextures(loaded.textures);return;}
       realistic=loaded;realisticError=null;
     }catch(e){realisticError=e.message;throw e;}
     finally{loading=null;}
   }
   if(!disposed&&request===modeRequest)applyMode(next);
   return mode;
 }
 function update(result,{preview:approx=false,revision:rev=null}={}){
   requireThat(!disposed,'Viewport disposed');
   if(rev!==null&&rev<revision)return {revision,preview,ignored:true};
   const pose=unpackPose(result);
   requireThat(pose&&pose.topologySignature===BODY_SIG&&finite(pose.v,source.body.v.length)&&Number.isFinite(pose.h),'Invalid authoritative body pose');
   requireThat(pose.nails&&Object.keys(pose.nails).length===20,'Missing authoritative nail carrier positions');
   for(const [id,s]of source.nails)requireThat(finite(pose.nails[id],s.positions.length),'Invalid nail carrier '+id);
   const authoritative=finite(pose.cornerNormals,source.body.cornerIndices.length*3)&&finite(pose.normals,source.body.v.length);
   requireThat(authoritative||approx,'Final viewport update requires authoritative B3 corner normals');
   const normalMode=body.update(authoritative?{v:pose.v,normals:pose.normals,cornerNormals:pose.cornerNormals}:{v:pose.v},{allowGenericNormals:approx&&!authoritative});
   for(const [id,a]of nails){
     const rest=source.nails.get(id),v=pose.nails[id],last=lastNailPositions.get(id);
     let identical=true;
     for(let i=0;i<v.length;i++)if(!Object.is(v[i],last[i])){identical=false;break;}
     if(identical)continue;
     if(same(v,rest.positions))a.update({v,normals:rest.normals,cornerNormals:rest.cornerNormals});
     else a.update({v},{allowGenericNormals:true});
     last.set(v);
   }
   // Exactly the B4 rigid-preview displacement contract; no face/neck changes.
   if(v2)v2.update(pose.h,result);else head.mesh.position.set(0,pose.h,0);
   headOffset=pose.h;preview=!authoritative;revision=rev??revision+1;schedule();
   return {revision,preview,normalMode:normalMode.normalMode,headOffset};
 }
 function setLighting(mood,settings={}){light.setMood(mood,settings);schedule();}
 function stats(){
   return {view,mode,revision,preview,headOffset,coverage:coverageEnabled,headProvisional:true,joined:false,eyeOralHeadMaterial:v2?'actual V2 material slots; realtime PBR approximation':'unassigned',visible:{...visible},body:body.describe(),head:v2?{signature:HEAD_SIG,attached:true,componentCount:v2.map.size}:head.describe(),v2Components:v2?[...v2.map.keys()]:[],nailCount:nails.size,visibleNails:[...nails.values()].filter(a=>a.mesh.visible).length,nailNormalModes:[...nails].map(([id,a])=>[id,a.describe().normalMode]),realisticStatus:realistic?{tiles:realistic.tiles,mapCount:realistic.mapCount,source:'P2.3M body only',productionEquivalent:false}:null,realisticError,drawCalls:renderer.info.render.calls,triangles:renderer.info.render.triangles,webGL2:renderer.getContext() instanceof WebGL2RenderingContext,caveats:VIEWPORT_CAVEATS};
 }
 function dispose(){
   if(disposed)return;disposed=true;if(raf)cancelAnimationFrame(raf);
   ro.disconnect();controls?.dispose();for(const a of [body,...(head?[head]:[]),...nails.values()])a.dispose();v2?.dispose();
   light.dispose();gray.dispose();headMaterial.dispose();nailMaterial.dispose();
   if(realistic){realistic.materials.forEach(m=>m.dispose());disposeTextures(realistic.textures);}
   renderer.dispose();renderer.domElement.remove();
 }
 setView('front');update(model.evaluate({},{normals:true,nails:true}));fit();
 return Object.freeze({update,setView,setMode,setLighting,setVisibility,setCoverage,fit,resize,stats,renderNow:draw,dispose,canvas:renderer.domElement});
}
