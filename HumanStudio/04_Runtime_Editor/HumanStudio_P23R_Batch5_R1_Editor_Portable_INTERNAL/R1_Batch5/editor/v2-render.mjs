/** Actual V2 component geometry adapter + deliberately approximate realtime PBR.
 * The source Blender node graphs remain authoritative; no generated actor geometry.
 */
import * as THREE from 'three';
const requireThat=(x,m)=>{if(!x)throw Error(m);};
const srgb=(x)=>x<=.04045?x/12.92:((x+.055)/1.055)**2.4;
const hex=s=>[0,2,4].map(i=>srgb(parseInt(s.slice(i,i+2),16)/255));
const mix=(a,b,t)=>a.map((x,i)=>x+(b[i]-x)*Math.max(0,Math.min(1,t)));
const lookup=(bundle,asset,path)=>bundle.assets.get(asset)?.metadata.get(path);
export async function loadV2Materials(bundle,{forExport=false}={}){
 const spec=lookup(bundle,'v2.materials','materials/Material_Spec.json');
 requireThat(spec?.materials,'Verified source V2 material metadata missing');
 const irisRecord=bundle.assets.get('v2.texture.iris.blue_gray')?.records.find(r=>r.role==='texture.original');
 requireThat(irisRecord?.data,'Verified actual blue-gray iris missing');
 requireThat(typeof createImageBitmap==='function','Browser image decode required');
 const image=await createImageBitmap(new Blob([irisRecord.data],{type:'image/png'}),{imageOrientation:forExport?'none':'flipY',premultiplyAlpha:'none',colorSpaceConversion:'none'});
 const iris=new THREE.Texture(image);iris.name='Iris_V2_blue_gray.png';iris.colorSpace=THREE.SRGBColorSpace;iris.flipY=false;iris.needsUpdate=true;
 iris.wrapS=iris.wrapT=THREE.ClampToEdgeWrapping;
 const byName=new Map(spec.materials.map(x=>[x.name,x]));
 return {spec,byName,iris,dispose(){iris.dispose();image.close?.();}};
}
function putVertexVectors(g,p,n){
 const P=new Float32Array(g.cornerCount*3),N=new Float32Array(g.cornerCount*3);
 for(let i=0;i<g.cornerCount;i++){const a=3*g.cornerIndices[i],b=3*i;P[b]=p[a];P[b+1]=p[a+2];P[b+2]=-p[a+1];N[b]=n[b];N[b+1]=n[b+2];N[b+2]=-n[b+1];}
 return {P,N};
}
function generatedIrisUV(local){
 const p=local.positions,C=local.cornerCount,uv=new Float32Array(2*C);let minX=Infinity,maxX=-Infinity,minZ=Infinity,maxZ=-Infinity;
 for(let i=0;i<p.length;i+=3){minX=Math.min(minX,p[i]);maxX=Math.max(maxX,p[i]);minZ=Math.min(minZ,p[i+2]);maxZ=Math.max(maxZ,p[i+2]);}
 for(let i=0;i<C;i++){const a=3*local.cornerIndices[i];uv[2*i]=.5+2.16*((p[a]-minX)/(maxX-minX)-.5);uv[2*i+1]=.5+2.16*((p[a+2]-minZ)/(maxZ-minZ)-.5);}
 return uv;
}
function skinColor(actor,materialSet){
 const g=actor.localGeometry,mask=g.attributes.get('HS_Skin_Masks'),lip=g.attributes.get('HS_LipMask');
 requireThat(mask?.length===g.vertexCount*4,'Missing actual V2 skin mask fields');
 const tint=materialSet.byName.get('HS_Skin_Head')?.HS_SKIN_MASTERInputs?.['Skin Tint']??[.545724,.287441,.208637];
 const colors=new Float32Array(g.cornerCount*3),red=hex('BE7969'),mute=hex('AF8980'),light=hex('D8B29B'),lipColor=hex('A56A61');
 for(let i=0;i<g.cornerCount;i++){const k=g.cornerIndices[i],a=4*k;let rgb=mix(tint.slice(0,3),red,mask[a]*.78);rgb=mix(rgb,mute,mask[a+1]*.67);rgb=mix(rgb,light,mask[a+2]*.74);rgb=mix(rgb,lipColor,(lip?.[k]??0)*.93);colors.set(rgb,3*i);}
 return colors;
}
function hairColor(actor){
 const g=actor.localGeometry,w=g.attributes.get('HS_V2_HairCoverage');if(!w)return null;
 const a=new Float32Array(g.cornerCount*4);
 for(let i=0;i<g.cornerCount;i++){a[4*i]=1;a[4*i+1]=1;a[4*i+2]=1;a[4*i+3]=Math.max(0,Math.min(1,w[g.cornerIndices[i]]));}return a;
}
function makeMaterials(actor,materialSet,gray=false){
 return actor.materialSlots.map(name=>{
  const m=materialSet.byName.get(name);requireThat(m,'Missing source material '+name);
  if(gray)return new THREE.MeshStandardMaterial({name:'Gray '+name,color:0xbcb9b5,roughness:.77});
  const p=m.principledDefaults??{},rgb=p['Base Color']??m.diffuseColor??[.5,.5,.5],roughness=p.Roughness??m.roughness??.45,metalness=p.Metallic??m.metallic??0;
  let result=new THREE.MeshStandardMaterial({name,color:new THREE.Color(rgb[0],rgb[1],rgb[2]),roughness,metalness});
  if(name==='HS_Skin_Head'){result.color.setRGB(1,1,1);result.vertexColors=true;result.roughness=.47;}
  if(name.includes('Optical sclera')){result.color.setRGB(.78,.73,.69);result.roughness=.20;}
  if(name.includes('Optical iris')){result.color.setRGB(1,1,1);result.map=materialSet.iris;result.roughness=.19;}
  if(name.includes('Optical pupil')){result.color.setRGB(.023,.019,.017);result.roughness=.19;}
  if(name.includes('eyebrow fibers')||name.includes('eyelash fibers')){result.vertexColors=true;result.transparent=true;result.alphaTest=.025;result.depthWrite=false;result.side=THREE.DoubleSide;}
  return result;
 });
}
function addGroups(g,source,materials){
 if(materials<=1)return;
 const face=source.faceMaterials,triangleFace=source.triangleFaces;
 requireThat(face&&triangleFace,'Missing actual multi-material face mapping');
 let start=0,last=face[triangleFace[0]];
 for(let i=1;i<triangleFace.length;i++){const k=face[triangleFace[i]];if(k!==last){g.addGroup(3*start,3*(i-start),last);last=k;start=i;}}
 g.addGroup(3*start,3*(triangleFace.length-start),last);
}
export function makeActorRenderGeometry(actor,materialSet,{forExport=false,geometry=null}={}){
 const g=geometry??actor.geometry,local=actor.localGeometry;
 const out=new THREE.BufferGeometry();
 const {P,N}=putVertexVectors(g,g.positions,g.cornerNormals);
 out.setAttribute('position',new THREE.BufferAttribute(P,3));out.setAttribute('normal',new THREE.BufferAttribute(N,3));
 out.setIndex(new THREE.BufferAttribute(g.triangleCorners.slice(),1));
 let uv=g.uv?.slice(),derivedUV=false;
 if(!uv&&actor.id.startsWith('v2.eye.')){uv=generatedIrisUV(local);derivedUV=true;}
 if(uv){
  if(forExport)for(let i=1;i<uv.length;i+=2)uv[i]=1-uv[i];
  out.setAttribute('uv',new THREE.BufferAttribute(uv,2));
 }
 if(actor.id==='v2.head'||actor.id==='v2.neck')out.setAttribute('color',new THREE.BufferAttribute(skinColor(actor,materialSet),3));
 if(actor.id.startsWith('v2.brow.')||actor.id.startsWith('v2.lash.')){const a=hairColor(actor);if(a)out.setAttribute('color',new THREE.BufferAttribute(a,4));}
 addGroups(out,g,actor.materialSlots.length);
 if(forExport){
  const C=g.cornerCount;
  out.setAttribute('HS_VERTEX_ID',new THREE.BufferAttribute(Float32Array.from(g.cornerIndices),1));
  out.setAttribute('HS_CORNER_ID',new THREE.BufferAttribute(Float32Array.from({length:C},(_,i)=>i),1));
  if(g.uv){out.setAttribute('HS_U',new THREE.BufferAttribute(Float32Array.from({length:C},(_,i)=>g.uv[i*2]),1));out.setAttribute('HS_V',new THREE.BufferAttribute(Float32Array.from({length:C},(_,i)=>g.uv[i*2+1]),1));}
  for(let j=0;j<3;j++)out.setAttribute(['HS_NX','HS_NY','HS_NZ'][j],new THREE.BufferAttribute(Float32Array.from({length:C},(_,i)=>N[i*3+j]),1));
 }
 out.computeBoundingBox();out.computeBoundingSphere();
 return {geometry:out,derivedUV,materials:makeMaterials(actor,materialSet,false)};
}
export function createV2Meshes(actors,materialSet){
 const map=new Map();for(const [id,a] of actors){
  const o=makeActorRenderGeometry(a,materialSet),gray=makeMaterials(a,materialSet,true);
  const mesh=new THREE.Mesh(o.geometry,gray.length===1?gray[0]:gray);
  mesh.name=a.objectName;mesh.userData={assetId:id,sourceRole:a.role,derivedIrisUV:o.derivedUV};
  map.set(id,{mesh,geometry:o.geometry,gray,real:o.materials,actor:a,wire:null});
 }
 function setMode(mode){
  for(const x of map.values()){
   x.mesh.material=mode==='realistic'?(x.real.length===1?x.real[0]:x.real):(x.gray.length===1?x.gray[0]:x.gray);
   if(mode==='wire'&&!x.wire){const g=x.actor.geometry,edge=[],offset=0;let o=0;
    for(const n of g.faceCounts){for(let i=0;i<n;i++){edge.push(o+i,o+(i+1)%n);}o+=n;}
    const lines=new THREE.BufferGeometry();lines.setAttribute('position',x.geometry.getAttribute('position'));lines.setIndex(new THREE.BufferAttribute(Uint32Array.from(edge),1));x.wire=new THREE.LineSegments(lines,new THREE.LineBasicMaterial({color:0x253247,transparent:true,opacity:.35}));x.mesh.add(x.wire);}
   if(x.wire)x.wire.visible=mode==='wire';
  }
 }
 function update(h,result){
  for(const x of map.values())x.mesh.position.set(0,h,0);
  const collar=result?.v2Components?.find(x=>x.id==='v2.neck');
  if(collar?.geometry?.cornerNormals){const nd=collar.geometry.cornerNormals,attr=map.get('v2.neck').geometry.getAttribute('normal');
   for(let i=0;i<nd.length;i+=3){attr.array[i]=nd[i];attr.array[i+1]=nd[i+2];attr.array[i+2]=-nd[i+1];}attr.needsUpdate=true;
  }
 }
 return {map,meshes:[...map.values()].map(x=>x.mesh),setMode,update,dispose(){for(const x of map.values()){x.geometry.dispose();for(const m of [...x.gray,...x.real])m.dispose();if(x.wire){x.wire.geometry.dispose();x.wire.material.dispose();}}materialSet.dispose();}};
}
